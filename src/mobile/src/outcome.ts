export type ScanOutcome = {
  kind: "admitted" | "duplicate" | "pending" | "invalid" | "wrong_performance" | "unconfirmed" | "access_denied";
  title: string;
  detail: string;
  humanCode?: string;
  admittedAt?: string;
  buyerName?: string;
  orderTicketCount?: number;
};

type ResponseBody = Record<string, unknown>;

export function outcomeFromResponse(status: number, body: ResponseBody): ScanOutcome {
  if (status === 200 && body.result === "admitted" && typeof body.human_code === "string" && typeof body.admitted_at === "string") {
    return { kind: "admitted", title: "Ingreso confirmado", detail: "La entrada fue admitida.", humanCode: body.human_code, admittedAt: body.admitted_at };
  }
  if (status === 200 && body.result === "already_admitted" && typeof body.human_code === "string" && typeof body.admitted_at === "string"
      && typeof body.buyer_name === "string" && Number.isInteger(body.order_ticket_count)) {
    return { kind: "duplicate", title: "Ya había ingresado", detail: "No se registró otro ingreso.", humanCode: body.human_code,
      admittedAt: body.admitted_at,
      buyerName: body.buyer_name,
      orderTicketCount: body.order_ticket_count as number };
  }
  if (status === 401 || status === 403) return { kind: "access_denied", title: "Acceso vencido o revocado", detail: "Volvé a ingresar o consultá tu asignación de puerta." };
  if (body.code === "pending_payment") return { kind: "pending", title: "Pago pendiente", detail: "No se registró el ingreso. Consultá a la persona responsable de la puerta." };
  if (body.code === "wrong_performance") return { kind: "wrong_performance", title: "Otra función", detail: "Esta entrada corresponde a otra función. No se registró el ingreso." };
  if (["unknown_ticket", "invalid_ticket", "invalid_code", "paper_mode"].includes(String(body.code))) {
    return { kind: "invalid", title: body.code === "paper_mode" ? "Control en papel" : "Entrada no válida", detail: "No se registró el ingreso. Revisá el código o el modo de esta función." };
  }
  return { kind: "unconfirmed", title: "Sin confirmar", detail: "No recibimos una confirmación válida. Conservá este código y reintentá." };
}

export function unconfirmedOutcome(reason: "offline" | "timeout" | "network"): ScanOutcome {
  const details = {
    offline: "El teléfono no tiene conexión. No se registró ningún ingreso; reintentá cuando vuelva la red.",
    timeout: "La respuesta tardó demasiado. El servidor podría haber registrado el ingreso; reintentá este mismo código para conocer el estado definitivo.",
    network: "No pudimos conectar. El servidor podría haber registrado el ingreso; reintentá este mismo código para conocer el estado definitivo.",
  };
  return { kind: "unconfirmed", title: "Sin confirmar", detail: details[reason] };
}
