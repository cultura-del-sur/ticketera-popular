import { useEffect, useRef, useState } from "react";
import { CameraView, useCameraPermissions, type BarcodeScanningResult } from "expo-camera";
import * as SecureStore from "expo-secure-store";
import * as Network from "expo-network";
import { StatusBar } from "expo-status-bar";
import { AccessibilityInfo, Linking, Platform, PlatformColor, Pressable, ScrollView, StyleSheet, Text, TextInput, View, type ColorValue } from "react-native";
import { apiBase, endpointReady, listDoorPerformances, signIn, submitScan, webBase, type DoorPerformance } from "./src/api";
import { unconfirmedOutcome, type ScanOutcome } from "./src/outcome";

const TOKEN_KEY = "door-mobile-token";
type Phase = "scanning" | "checking" | "result";

const accents: Record<ScanOutcome["kind"], ColorValue> = {
  admitted: Platform.OS === "ios" ? PlatformColor("systemGreen") : PlatformColor("@android:color/holo_green_dark"),
  duplicate: Platform.OS === "ios" ? PlatformColor("systemOrange") : PlatformColor("@android:color/holo_orange_dark"),
  pending: Platform.OS === "ios" ? PlatformColor("systemOrange") : PlatformColor("@android:color/holo_orange_dark"),
  invalid: Platform.OS === "ios" ? PlatformColor("systemRed") : PlatformColor("@android:color/holo_red_dark"),
  wrong_performance: Platform.OS === "ios" ? PlatformColor("systemRed") : PlatformColor("@android:color/holo_red_dark"),
  unconfirmed: Platform.OS === "ios" ? PlatformColor("systemGray") : PlatformColor("@android:color/darker_gray"),
  access_denied: Platform.OS === "ios" ? PlatformColor("systemRed") : PlatformColor("@android:color/holo_red_dark"),
};

function ActionButton({ label, onPress, disabled = false }: { label: string; onPress: () => void; disabled?: boolean }) {
  return <Pressable accessibilityRole="button" accessibilityLabel={label} disabled={disabled} onPress={onPress}
    style={[styles.button, disabled && styles.buttonDisabled]}><Text style={styles.buttonText}>{label}</Text></Pressable>;
}

function outcomeAnnouncement(result: ScanOutcome) {
  return result.title + ". " + result.detail
    + (result.humanCode ? " Código " + result.humanCode + "." : "")
    + (result.admittedAt ? " Primer ingreso: " + new Date(result.admittedAt).toLocaleString("es-AR") + "." : "")
    + (result.kind === "duplicate" && result.buyerName ? " Compró: " + result.buyerName + ". Pedido de " + result.orderTicketCount + " entradas." : "");
}

export default function App() {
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
  }, []);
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

  return <ScrollView contentContainerStyle={styles.screen} keyboardShouldPersistTaps="handled">
    <StatusBar style="dark" />
    <Text style={styles.title} accessibilityRole="header">Puerta · Ticketera Popular</Text>
    {!endpointReady() && <Text style={styles.error}>Falta EXPO_PUBLIC_API_BASE_URL con la dirección del servidor.</Text>}
    {error ? <Text style={styles.error} accessibilityLiveRegion="assertive">{error}</Text> : null}
    {loading && <Text accessibilityLiveRegion="polite">Cargando…</Text>}
    {!loading && !token && <View style={styles.section}>
      <Text style={styles.heading} accessibilityRole="header">Ingresar</Text>
      <TextInput style={styles.input} value={username} onChangeText={setUsername} placeholder="Usuario" autoCapitalize="none" autoCorrect={false} accessibilityLabel="Usuario" />
      <TextInput style={styles.input} value={password} onChangeText={setPassword} placeholder="Contraseña" secureTextEntry accessibilityLabel="Contraseña" />
      <ActionButton label="Ingresar a puerta" onPress={() => void login()} disabled={!endpointReady()} />
    </View>}
    {!loading && token && !selected && <View style={styles.section}>
      <Text style={styles.heading} accessibilityRole="header">Mis funciones de puerta</Text>
      {performances.length === 0 && <Text>No tenés funciones asignadas. Pedí acceso a la administración del espacio.</Text>}
      {performances.map((item) => <Pressable key={item.id} style={styles.performance} accessibilityRole="button"
        accessibilityLabel={"Abrir puerta de " + item.event_title + ", " + item.venue.name + ", " + item.starts_at_local.replace("T", " ")}
        onPress={() => { setSelected(item); nextScan(); }}><Text style={styles.performanceTitle}>{item.event_title}</Text><Text>{item.venue.name}</Text><Text>Inicio local: {item.starts_at_local.replace("T", " ")} ({item.venue.timezone})</Text></Pressable>)}
      <ActionButton label="Actualizar funciones" onPress={() => { setLoading(true); listDoorPerformances(token).then(setPerformances).catch(() => setError("No pudimos actualizar. Revisá la red.")).finally(() => setLoading(false)); }} />
      <ActionButton label="Salir" onPress={() => void logout()} />
    </View>}
    {!loading && token && selected && <View style={styles.section}>
      <Text style={styles.heading} accessibilityRole="header">{selected.event_title}</Text>
      <Text>{selected.venue.name} · {selected.starts_at_local.replace("T", " ")}</Text>
      {permission?.granted ? <View style={styles.cameraFrame}>
        <CameraView style={styles.camera} facing="back" barcodeScannerSettings={{ barcodeTypes: ["qr"] }}
          onBarcodeScanned={phase === "scanning" ? scanned : undefined} accessibilityLabel="Visor de cámara para escanear códigos QR" />
      </View> : <View style={styles.permission}><Text>La cámara necesita permiso para escanear entradas.</Text><ActionButton label="Dar permiso a la cámara" onPress={() => void requestPermission()} /></View>}
      {phase === "scanning" && <Text style={styles.instruction} accessibilityLiveRegion="polite">Apuntá al QR de una entrada. Se procesará un solo código.</Text>}
      {phase === "checking" && <Text style={styles.checking} accessibilityLiveRegion="assertive">Verificando con el servidor… No admitas hasta ver el resultado.</Text>}
      {outcome && <View style={[styles.result, { borderColor: accents[outcome.kind] }]} accessible accessibilityLiveRegion="assertive" accessibilityLabel={outcomeAnnouncement(outcome)}>
        <Text style={styles.resultTitle}>{outcome.title}</Text><Text style={styles.resultDetail}>{outcome.detail}</Text>
        {outcome.humanCode && <Text selectable style={styles.code}>Código {outcome.humanCode}</Text>}
        {outcome.admittedAt && <Text>Primer ingreso: {new Date(outcome.admittedAt).toLocaleString("es-AR")}</Text>}
        {outcome.kind === "duplicate" && outcome.buyerName && <Text>Compró: {outcome.buyerName}. Pedido de {outcome.orderTicketCount ?? "?"} entradas.</Text>}
      </View>}
      {phase === "result" && <View style={styles.actions}>
        {outcome?.kind === "unconfirmed" && lastCode && <ActionButton label="Reintentar este código" onPress={() => void submit(lastCode)} />}
        <ActionButton label="Escanear otra entrada" onPress={nextScan} />
        {webBase && <ActionButton label="Abrir mesa web para ingreso manual" onPress={() => void openWebDesk()} />}
      </View>}
      <ActionButton label="Volver a mis funciones" onPress={() => { setSelected(null); nextScan(); }} />
    </View>}
    <Text style={styles.footer}>Servidor: {apiBase || "sin configurar"}. Se necesita conexión para confirmar ingresos.</Text>
  </ScrollView>;
}

const styles = StyleSheet.create({
  screen: { flexGrow: 1, backgroundColor: "#FFFFFF", padding: 20, paddingTop: 50, gap: 18 },
  title: { color: "#121212", fontSize: 27, fontWeight: "700" },
  heading: { color: "#121212", fontSize: 23, fontWeight: "700" },
  section: { gap: 14 },
  input: { borderColor: "#424242", borderWidth: 1, borderRadius: 8, padding: 12, fontSize: 18, color: "#121212" },
  button: { backgroundColor: "#073D31", borderRadius: 8, minHeight: 52, justifyContent: "center", paddingHorizontal: 18, paddingVertical: 12 },
  buttonDisabled: { backgroundColor: "#6B7470" },
  buttonText: { color: "#FFFFFF", fontSize: 18, fontWeight: "700", textAlign: "center" },
  performance: { borderColor: "#6B7470", borderWidth: 1, borderRadius: 10, padding: 16, gap: 5 },
  performanceTitle: { color: "#121212", fontSize: 20, fontWeight: "700" },
  cameraFrame: { height: 280, borderRadius: 12, overflow: "hidden", borderWidth: 2, borderColor: "#424242" },
  camera: { flex: 1 },
  permission: { gap: 12, padding: 18, borderWidth: 1, borderColor: "#6B7470", borderRadius: 10 },
  instruction: { fontSize: 18, color: "#121212" },
  checking: { fontSize: 20, fontWeight: "700", color: "#121212" },
  result: { borderWidth: 4, borderRadius: 12, padding: 18, gap: 10, backgroundColor: "#FFFFFF" },
  resultTitle: { fontSize: 28, fontWeight: "800", color: "#121212" },
  resultDetail: { fontSize: 19, color: "#121212" },
  code: { fontSize: 24, fontWeight: "700", color: "#121212" },
  actions: { gap: 10 },
  error: { color: "#9A1C1C", fontSize: 18, fontWeight: "700" },
  footer: { fontSize: 13, color: "#424242" },
});
