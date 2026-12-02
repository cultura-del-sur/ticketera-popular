import { createContext, useContext, useEffect, useRef, useState } from "react";
import { CameraView, useCameraPermissions, type BarcodeScanningResult } from "expo-camera";
import * as SecureStore from "expo-secure-store";
import * as Network from "expo-network";
import { StatusBar } from "expo-status-bar";
import { AccessibilityInfo, Animated, Appearance, Linking, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { apiBase, endpointReady, listDoorPerformances, signIn, submitScan, webBase, type DoorPerformance } from "./src/api";
import { unconfirmedOutcome, type ScanOutcome } from "./src/outcome";

const TOKEN_KEY = "door-mobile-token";
const THEME_KEY = "door-mobile-theme";
type Phase = "scanning" | "checking" | "result";
type Theme = "dark" | "light";
const ThemeContext = createContext<Theme>("dark");
const statusSymbols: Record<ScanOutcome["kind"], string> = {
  admitted: "✓", duplicate: "↺", pending: "◷", invalid: "!",
  wrong_performance: "!", unconfirmed: "⌁", access_denied: "!",
};
const statusLabels: Record<ScanOutcome["kind"], string> = {
  admitted: "INGRESO CONFIRMADO", duplicate: "YA REGISTRADA", pending: "PAGO PENDIENTE",
  invalid: "ENTRADA NO VÁLIDA", wrong_performance: "FUNCIÓN INCORRECTA",
  unconfirmed: "SIN CONFIRMAR", access_denied: "ACCESO DENEGADO",
};

function ActionButton({ label, onPress, disabled = false, variant = "primary" }: { label: string; onPress: () => void; disabled?: boolean; variant?: "primary" | "secondary" }) {
  const theme = useContext(ThemeContext);
  const styles = theme === "dark" ? darkStyles : lightStyles;
  return <Pressable accessibilityRole="button" accessibilityLabel={label} disabled={disabled} onPress={onPress}
    style={[styles.button, variant === "secondary" && styles.buttonSecondary, disabled && styles.buttonDisabled]}><Text style={[styles.buttonText, variant === "secondary" && styles.buttonSecondaryText]}>{label}</Text></Pressable>;
}

function outcomeAnnouncement(result: ScanOutcome) {
  return result.title + ". " + result.detail
    + (result.humanCode ? " Código " + result.humanCode + "." : "")
    + (result.admittedAt ? " Primer ingreso: " + new Date(result.admittedAt).toLocaleString("es-AR") + "." : "")
    + (result.kind === "duplicate" && result.buyerName ? " Compró: " + result.buyerName + ". Pedido de " + result.orderTicketCount + " entradas." : "");
}

export default function App() {
  const [theme, setTheme] = useState<Theme>("dark");
  const themeScale = useRef(new Animated.Value(1)).current;
  const styles = theme === "dark" ? darkStyles : lightStyles;
  const network = Network.useNetworkState();
  const [permission, requestPermission] = useCameraPermissions();
  const [token, setToken] = useState<string | null>(null);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [performances, setPerformances] = useState<DoorPerformance[]>([]);
  const [selected, setSelected] = useState<DoorPerformance | null>(null);
  const [phase, setPhase] = useState<Phase>("scanning");
  const [lastCode, setLastCode] = useState<string | null>(null);
  const [outcome, setOutcome] = useState<ScanOutcome | null>(null);
  const scanLocked = useRef(false);

  useEffect(() => {
    SecureStore.getItemAsync(TOKEN_KEY).then(setToken).catch(() => setError("No pudimos abrir la sesión guardada.")).finally(() => setLoading(false));
    SecureStore.getItemAsync(THEME_KEY).then((saved) => {
      if (saved === "dark" || saved === "light") setTheme(saved);
    }).catch(() => undefined);
  }, []);
  useEffect(() => { Appearance.setColorScheme(theme); }, [theme]);
  useEffect(() => {
    if (!token) return;
    setLoading(true);
    listDoorPerformances(token).then(setPerformances).catch((failure) => {
      const denied = failure instanceof Error && failure.message === "access_denied";
      setError(denied ? "La sesión venció. Volvé a ingresar." : "No pudimos cargar tus funciones. Revisá la conexión y reintentá.");
      if (denied) { void SecureStore.deleteItemAsync(TOKEN_KEY); setToken(null); }
    }).finally(() => setLoading(false));
  }, [token]);

  async function login() {
    if (!endpointReady()) { setError("Configurá la dirección segura del servidor antes de ingresar."); return; }
    setError(""); setLoading(true);
    const result = await signIn(username.trim(), password);
    setLoading(false);
    if ("error" in result) { setError(result.error); return; }
    try { await SecureStore.setItemAsync(TOKEN_KEY, result.token); setPassword(""); setToken(result.token); }
    catch { setError("No pudimos guardar la sesión de forma segura. Reintentá."); }
  }
  async function logout() {
    await SecureStore.deleteItemAsync(TOKEN_KEY).catch(() => undefined);
    setToken(null); setSelected(null); setPerformances([]); setOutcome(null); setLastCode(null);
    scanLocked.current = false; setPhase("scanning");
  }
  function showOutcome(result: ScanOutcome) {
    setOutcome(result); setPhase("result");
    AccessibilityInfo.announceForAccessibility(outcomeAnnouncement(result));
  }
  async function submit(code: string) {
    if (!token || !selected) return;
    setPhase("checking"); setLastCode(code); setOutcome(null);
    if (network.isConnected === false || network.isInternetReachable === false) { showOutcome(unconfirmedOutcome("offline")); return; }
    showOutcome(await submitScan(token, selected.id, code));
  }
  function scanned(result: BarcodeScanningResult) {
    if (scanLocked.current || phase !== "scanning" || !selected) return;
    scanLocked.current = true;
    void submit(result.data);
  }
  function nextScan() { setOutcome(null); setLastCode(null); setPhase("scanning"); scanLocked.current = false; }
  async function openWebDesk() {
    if (!selected || !webBase) return;
    try {
      const url = new URL(webBase);
      if (!url.hostname || url.username || url.password || url.search || url.hash) return;
      if (url.protocol !== "https:" && !(__DEV__ && url.protocol === "http:")) return;
      await Linking.openURL(webBase + "/workspace/door/" + encodeURIComponent(selected.id));
    } catch { setError("No pudimos abrir la mesa web. Abrila en el navegador cuando haya conexión."); }
  }
  function toggleTheme() {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    void SecureStore.setItemAsync(THEME_KEY, next).catch(() => undefined);
    void AccessibilityInfo.isReduceMotionEnabled().then((reduced) => {
      if (reduced) return;
      themeScale.setValue(0.84);
      Animated.timing(themeScale, { toValue: 1, duration: 180, useNativeDriver: true }).start();
    }).catch(() => undefined);
  }

  const outcomeSurface = outcome?.kind === "admitted" ? styles.resultSuccess
    : outcome?.kind === "duplicate" || outcome?.kind === "pending" ? styles.resultWarning
    : outcome?.kind === "unconfirmed" ? styles.resultUnconfirmed : styles.resultDanger;
  const outcomeIcon = outcome?.kind === "admitted" ? styles.resultIconSuccess
    : outcome?.kind === "duplicate" || outcome?.kind === "pending" ? styles.resultIconWarning
    : outcome?.kind === "unconfirmed" ? styles.resultIconUnconfirmed : styles.resultIconDanger;

  return <ThemeContext.Provider value={theme}><ScrollView style={styles.viewport} contentContainerStyle={styles.screen} keyboardShouldPersistTaps="handled">
    <StatusBar style={theme === "dark" ? "light" : "dark"} />
    <View style={styles.topBar}><View style={styles.brand}><View style={styles.brandMark}><Text style={styles.brandLetter}>T</Text><Text style={styles.brandSpark}>✳</Text></View><View><Text style={styles.brandSmall}>TICKETERA</Text><Text style={styles.brandLarge}>POPULAR</Text></View></View><Animated.View style={{ transform: [{ scale: themeScale }] }}><Pressable accessibilityRole="button" accessibilityLabel={`Activar tema ${theme === "dark" ? "claro" : "oscuro"}`} accessibilityState={{ selected: theme === "dark" }} onPress={toggleTheme} style={styles.themeButton}><Text style={styles.themeIcon}>{theme === "dark" ? "☀" : "◐"}</Text></Pressable></Animated.View></View>
    <View style={styles.pageIntro}><Text style={styles.eyebrow}>HERRAMIENTAS PARA EL EQUIPO</Text><Text style={styles.title} accessibilityRole="header">Puerta<Text style={styles.titleAccent}>.</Text></Text><Text style={styles.subtle}>Escaneo conectado · un ingreso confirmado por vez</Text></View>
    {!endpointReady() && <Text style={styles.error}>Falta EXPO_PUBLIC_API_BASE_URL con la dirección del servidor.</Text>}
    {error ? <Text style={styles.error} accessibilityLiveRegion="assertive">{error}</Text> : null}
    {loading && <Text style={styles.bodyText} accessibilityLiveRegion="polite">Cargando…</Text>}
    {!loading && !token && <View style={styles.section}>
      <Text style={styles.eyebrow}>ACCESO DEL EQUIPO</Text><Text style={styles.heading} accessibilityRole="header">Ingresar a puerta</Text>
      <Text style={styles.label}>Usuario</Text><TextInput style={styles.input} value={username} onChangeText={setUsername} placeholder="Tu usuario" placeholderTextColor={theme === "dark" ? "#bac7be" : "#66706d"} autoCapitalize="none" autoCorrect={false} accessibilityLabel="Usuario" />
      <Text style={styles.label}>Contraseña</Text><TextInput style={styles.input} value={password} onChangeText={setPassword} placeholder="Tu contraseña" placeholderTextColor={theme === "dark" ? "#bac7be" : "#66706d"} secureTextEntry accessibilityLabel="Contraseña" />
      <ActionButton label="Ingresar a puerta" onPress={() => void login()} disabled={!endpointReady()} />
    </View>}
    {!loading && token && !selected && <View style={styles.section}>
      <Text style={styles.eyebrow}>FUNCIONES ASIGNADAS</Text><Text style={styles.heading} accessibilityRole="header">Mis funciones</Text>
      {performances.length === 0 && <Text style={styles.bodyText}>No tenés funciones asignadas. Pedí acceso a la administración del espacio.</Text>}
      {performances.map((item) => <Pressable key={item.id} style={styles.performance} accessibilityRole="button"
        accessibilityLabel={"Abrir puerta de " + item.event_title + ", " + item.venue.name + ", " + item.starts_at_local.replace("T", " ")}
        onPress={() => { setSelected(item); nextScan(); }}><Text style={styles.performanceLabel}>{item.venue.name.toUpperCase()} · PUERTA</Text><Text style={styles.performanceTitle}>{item.event_title}</Text><Text style={styles.bodyText}>{item.venue.name}</Text><Text style={styles.metadata}>Inicio local: {item.starts_at_local.replace("T", " ")} ({item.venue.timezone})</Text><Text style={styles.performanceArrow}>Abrir función ↗</Text></Pressable>)}
      <ActionButton label="Actualizar funciones" onPress={() => { setLoading(true); listDoorPerformances(token).then(setPerformances).catch(() => setError("No pudimos actualizar. Revisá la red.")).finally(() => setLoading(false)); }} variant="secondary" />
      <ActionButton label="Salir" onPress={() => void logout()} variant="secondary" />
    </View>}
    {!loading && token && selected && <View style={styles.section}>
      <Text style={styles.eyebrow}>FUNCIÓN ASIGNADA · PUERTA</Text><Text style={styles.heading} accessibilityRole="header">{selected.event_title}</Text>
      <Text style={styles.subtle}>{selected.venue.name} · {selected.starts_at_local.replace("T", " ")}</Text>
      {permission?.granted ? phase === "result" ? <View style={styles.cameraPaused}><Text style={styles.cameraPausedText}>Lectura pausada · resultado de la última entrada</Text></View> : <View style={styles.cameraFrame}>
        <CameraView style={styles.camera} facing="back" barcodeScannerSettings={{ barcodeTypes: ["qr"] }}
          onBarcodeScanned={phase === "scanning" ? scanned : undefined} accessibilityLabel="Visor de cámara para escanear códigos QR" />
        <View pointerEvents="none" style={styles.scanOverlay}><View style={styles.scanGuide} /><Text style={styles.scanHint}>Ubicá el QR dentro del marco</Text></View>
      </View> : <View style={styles.permission}><Text style={styles.bodyText}>La cámara necesita permiso para escanear entradas.</Text><ActionButton label="Dar permiso a la cámara" onPress={() => void requestPermission()} /></View>}
      {phase === "scanning" && <Text style={styles.instruction} accessibilityLiveRegion="polite">Apuntá al QR de una entrada. Se procesará un solo código.</Text>}
      {phase === "checking" && <Text style={styles.checking} accessibilityLiveRegion="assertive">Verificando con el servidor… No admitas hasta ver el resultado.</Text>}
      {outcome && <View style={[styles.result, outcomeSurface]} accessible accessibilityLiveRegion="assertive" accessibilityLabel={outcomeAnnouncement(outcome)}>
        <View style={[styles.resultIcon, outcomeIcon]}><Text style={styles.resultIconText}>{statusSymbols[outcome.kind]}</Text></View>
        <View style={styles.resultCopy}><Text style={styles.resultLabel}>{statusLabels[outcome.kind]}</Text><Text style={styles.resultTitle}>{outcome.title}</Text><Text style={styles.resultDetail}>{outcome.detail}</Text>
          {outcome.humanCode && <Text selectable style={styles.code}>Entrada {outcome.humanCode}</Text>}
          {outcome.admittedAt && <Text style={styles.resultMeta}>Primer ingreso: {new Date(outcome.admittedAt).toLocaleString("es-AR")}</Text>}
          {outcome.kind === "duplicate" && outcome.buyerName && <Text style={styles.resultMeta}>Compró: {outcome.buyerName}. Pedido de {outcome.orderTicketCount ?? "?"} entradas.</Text>}
        </View>
      </View>}
      {phase === "result" && <View style={styles.actions}>
        {outcome?.kind === "unconfirmed" && lastCode && <ActionButton label="Reintentar este código" onPress={() => void submit(lastCode)} />}
        <ActionButton label="Escanear otra entrada" onPress={nextScan} />
        {webBase && <ActionButton label="Abrir mesa web para ingreso manual" onPress={() => void openWebDesk()} variant="secondary" />}
      </View>}
      <ActionButton label="Volver a mis funciones" onPress={() => { setSelected(null); nextScan(); }} variant="secondary" />
    </View>}
    <Text style={styles.footer}>Servidor: {apiBase || "sin configurar"}. Se necesita conexión para confirmar ingresos.</Text>
  </ScrollView></ThemeContext.Provider>;
}

function createStyles(theme: Theme) {
  const dark = theme === "dark";
  const c = dark ? {
    background: "#262D2E", surface: "#333C3C", foreground: "#EEE9DF", muted: "#C6D0CA",
    border: "#65706B", accent: "#F47756", accentText: "#FFA184", button: "#465253",
    buttonText: "#FBF7EF", input: "#303939", success: "#284B3D", successBorder: "#77BD99",
    warning: "#544830", warningBorder: "#E2BC69", danger: "#593C36", dangerBorder: "#E38E79",
    uncertain: "#414D4A", uncertainBorder: "#A6B2AE",
  } : {
    background: "#F6F2E9", surface: "#FFFDF8", foreground: "#1A2528", muted: "#58615F",
    border: "#C9C6BC", accent: "#ED6242", accentText: "#A43823", button: "#1A2528",
    buttonText: "#FFFFFF", input: "#FFFFFF", success: "#DCF1E8", successBorder: "#5EA789",
    warning: "#FFF0CD", warningBorder: "#BD862A", danger: "#FCE4DE", dangerBorder: "#BF5B41",
    uncertain: "#E5E8E7", uncertainBorder: "#74817D",
  };
  const serif = Platform.OS === "ios" ? "Georgia" : "serif";
  return StyleSheet.create({
    viewport: { backgroundColor: c.background },
    screen: { flexGrow: 1, paddingHorizontal: 20, paddingTop: 54, paddingBottom: 30, gap: 22, backgroundColor: c.background },
    topBar: { minHeight: 53, flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 14, borderBottomWidth: 1, borderBottomColor: c.border, paddingBottom: 14 },
    brand: { flexDirection: "row", alignItems: "center", gap: 10 },
    brandMark: { width: 43, height: 43, borderRadius: 22, backgroundColor: c.accent, alignItems: "center", justifyContent: "center" },
    brandLetter: { color: "#1A2528", fontFamily: serif, fontSize: 29, fontWeight: "800", lineHeight: 37 },
    brandSpark: { position: "absolute", top: -8, right: -5, color: c.foreground, fontSize: 19 },
    brandSmall: { color: c.foreground, fontSize: 11, fontWeight: "800", lineHeight: 12, letterSpacing: .5 },
    brandLarge: { color: c.foreground, fontSize: 16, fontWeight: "900", lineHeight: 17, letterSpacing: -.4 },
    themeButton: { width: 43, height: 43, borderRadius: 22, borderWidth: 1, borderColor: c.foreground, alignItems: "center", justifyContent: "center" },
    themeIcon: { color: c.foreground, fontSize: 22, lineHeight: 27 },
    pageIntro: { gap: 7, marginTop: 10 },
    eyebrow: { color: c.foreground, fontSize: 10, fontWeight: "900", letterSpacing: 1.7 },
    title: { color: c.foreground, fontFamily: serif, fontSize: 55, fontWeight: "700", letterSpacing: -2.5, lineHeight: 62 },
    titleAccent: { color: c.accentText },
    subtle: { color: c.muted, fontSize: 15, lineHeight: 22 },
    section: { gap: 14, padding: 19, borderWidth: 1, borderColor: c.border, borderRadius: 10, backgroundColor: c.surface },
    heading: { color: c.foreground, fontFamily: serif, fontSize: 28, fontWeight: "700", letterSpacing: -.7 },
    label: { color: c.foreground, fontSize: 13, fontWeight: "800", marginBottom: -8 },
    input: { borderColor: c.border, borderWidth: 1, borderRadius: 7, paddingHorizontal: 14, paddingVertical: 12, minHeight: 50, fontSize: 17, color: c.foreground, backgroundColor: c.input },
    button: { backgroundColor: c.button, borderColor: dark ? "#ACB8B1" : c.button, borderWidth: 1, borderRadius: 6, minHeight: 52, justifyContent: "center", paddingHorizontal: 18, paddingVertical: 12 },
    buttonSecondary: { backgroundColor: "transparent", borderColor: c.border },
    buttonDisabled: { opacity: .45 },
    buttonText: { color: c.buttonText, fontSize: 16, fontWeight: "800", textAlign: "center" },
    buttonSecondaryText: { color: c.foreground },
    performance: { borderColor: c.border, borderWidth: 1, borderRadius: 9, padding: 18, gap: 6, backgroundColor: c.background },
    performanceLabel: { color: c.accentText, fontSize: 10, fontWeight: "900", letterSpacing: 1.1 },
    performanceTitle: { color: c.foreground, fontFamily: serif, fontSize: 27, fontWeight: "700", letterSpacing: -.6 },
    performanceArrow: { color: c.foreground, fontSize: 13, fontWeight: "800", marginTop: 5 },
    bodyText: { color: c.foreground, fontSize: 16, lineHeight: 23 },
    metadata: { color: c.muted, fontSize: 13, lineHeight: 19 },
    cameraFrame: { height: 285, borderRadius: 11, overflow: "hidden", borderWidth: 1, borderColor: c.border, backgroundColor: "#202B2C" },
    camera: { flex: 1 },
    cameraPaused: { minHeight: 52, borderRadius: 9, borderWidth: 1, borderColor: c.border, backgroundColor: c.background, alignItems: "center", justifyContent: "center", paddingHorizontal: 12 },
    cameraPausedText: { color: c.muted, fontSize: 12, fontWeight: "800", textAlign: "center" },
    scanOverlay: { position: "absolute", top: 0, bottom: 0, left: 0, right: 0, alignItems: "center", justifyContent: "center", gap: 13 },
    scanGuide: { width: 190, height: 190, borderWidth: 3, borderColor: "#F1CE71", borderRadius: 15 },
    scanHint: { color: "#FFFFFF", fontSize: 13, fontWeight: "700", textShadowColor: "#1A2528", textShadowRadius: 5 },
    permission: { gap: 12, padding: 18, borderWidth: 1, borderColor: c.border, borderRadius: 9 },
    instruction: { color: c.foreground, fontSize: 16, lineHeight: 23 },
    checking: { color: c.foreground, fontSize: 17, fontWeight: "800", lineHeight: 24, padding: 15, backgroundColor: c.uncertain, borderColor: c.uncertainBorder, borderWidth: 1, borderRadius: 8 },
    result: { borderWidth: 2, borderRadius: 10, padding: 16, gap: 14, flexDirection: "row" },
    resultSuccess: { backgroundColor: c.success, borderColor: c.successBorder },
    resultWarning: { backgroundColor: c.warning, borderColor: c.warningBorder },
    resultDanger: { backgroundColor: c.danger, borderColor: c.dangerBorder },
    resultUnconfirmed: { backgroundColor: c.uncertain, borderColor: c.uncertainBorder },
    resultIcon: { width: 42, height: 42, borderRadius: 21, alignItems: "center", justifyContent: "center", backgroundColor: dark ? "#71877C" : "#B6C9BE" },
    resultIconSuccess: { backgroundColor: "#177B59" },
    resultIconWarning: { backgroundColor: dark ? "#A17B2E" : "#D9AD58" },
    resultIconDanger: { backgroundColor: dark ? "#A43823" : "#BF5B41" },
    resultIconUnconfirmed: { backgroundColor: dark ? "#65736E" : "#A4AFA9" },
    resultIconText: { color: "#FFFFFF", fontSize: 23, fontWeight: "900", lineHeight: 30 },
    resultCopy: { flex: 1, gap: 5 },
    resultLabel: { color: c.foreground, fontSize: 10, fontWeight: "900", letterSpacing: 1.2 },
    resultTitle: { color: c.foreground, fontFamily: serif, fontSize: 26, fontWeight: "700", lineHeight: 31 },
    resultDetail: { color: c.foreground, fontSize: 16, lineHeight: 23 },
    code: { color: c.foreground, fontSize: 23, fontWeight: "800", letterSpacing: 1.1, marginTop: 5 },
    resultMeta: { color: c.foreground, fontSize: 14, lineHeight: 20 },
    actions: { gap: 10 },
    error: { color: c.foreground, backgroundColor: c.danger, borderColor: c.dangerBorder, borderWidth: 1, borderRadius: 8, padding: 15, fontSize: 16, fontWeight: "700" },
    footer: { color: c.muted, fontSize: 12, lineHeight: 18, marginTop: "auto", paddingTop: 15, borderTopWidth: 1, borderColor: c.border },
  });
}

const darkStyles = createStyles("dark");
const lightStyles = createStyles("light");
