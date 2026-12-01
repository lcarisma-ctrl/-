// ============================================================================
// 똑똑쌤 — Supabase Auth "Send SMS Hook" → 솔라피(SOLAPI) 문자 발송
//  2026-12-01 · v61
//
//  흐름
//   앱: supabase.auth.signInWithOtp({ phone })  →  GoTrue가 인증번호를 만들고
//   이 함수(HTTP POST)를 호출 → 솔라피 /messages/v4/send 로 문자 발송 → 200
//   앱: verifyOtp({ phone, token, type:'sms' }) → 세션(access/refresh) 발급
//
//  지키는 것
//   ·키는 Edge Function secrets 로만 받는다(코드·저장소·문서에 값 없음)
//     - SOLAPI_API_KEY / SOLAPI_API_SECRET / SOLAPI_SENDER
//     - SEND_SMS_HOOK_SECRET  (Supabase Auth 훅 서명 검증용, v1,whsec_…)
//   ·인증번호는 로그에 남기지 않는다. phone은 뒷자리 4자리만 기록한다.
//   ·발송 기록은 phone_verifications 에 남긴다(service_role).
// ============================================================================

const enc = new TextEncoder();

function b64ToBytes(b64: string): Uint8Array {
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function hex(bytes: Uint8Array): string {
  return Array.from(bytes).map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function hmacSha256Hex(secret: string, message: string): Promise<string> {
  const key = await crypto.subtle.importKey(
    "raw",
    enc.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const sig = await crypto.subtle.sign("HMAC", key, enc.encode(message));
  return hex(new Uint8Array(sig));
}

async function hmacSha256B64(keyBytes: Uint8Array, message: string): Promise<string> {
  const key = await crypto.subtle.importKey(
    "raw",
    keyBytes,
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const sig = await crypto.subtle.sign("HMAC", key, enc.encode(message));
  let bin = "";
  const bytes = new Uint8Array(sig);
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
}

/** Supabase 훅 서명(standardwebhooks) 검증. 실패하면 false. */
async function verifyHookSignature(
  rawBody: string,
  headers: Headers,
  secretValue: string,
): Promise<boolean> {
  const id = headers.get("webhook-id") || "";
  const ts = headers.get("webhook-timestamp") || "";
  const sigHeader = headers.get("webhook-signature") || "";
  if (!id || !ts || !sigHeader) return false;

  // 비밀값은 "v1,whsec_<base64>" 형태. 서명 키는 whsec_ 뒤의 base64 바이트다.
  const secretPart = secretValue.includes("whsec_")
    ? secretValue.split("whsec_")[1]
    : secretValue;
  const keyBytes = b64ToBytes(secretPart.trim());
  const expected = await hmacSha256B64(keyBytes, `${id}.${ts}.${rawBody}`);

  // 헤더는 "v1,<sig> v1,<sig2>" 처럼 여러 개가 올 수 있다.
  return sigHeader.split(" ").some((part) => {
    const sig = part.includes(",") ? part.split(",")[1] : part;
    return timingSafeEqual(sig.trim(), expected);
  });
}

function timingSafeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

/**
 * 솔라피는 국내 수신번호를 '국가번호 없는' 형태로 받는다.
 *   +821092188577 → 821092188577 → 01092188577
 * 이미 010… 으로 오면 그대로 둔다. (솔라피 400: "국가번호 82가 중복 포함")
 */
function toKrLocal(phone: string): string {
  const d = phone.replace(/[^0-9]/g, '');
  if (d.startsWith('82')) return '0' + d.slice(2);
  return d;
}

/** 솔라피 v4 전송 — HMAC-SHA256 인증 헤더 */
async function sendSolapi(to: string, text: string): Promise<{ ok: boolean; status: number; body: string }> {
  const apiKey = Deno.env.get("SOLAPI_API_KEY") || "";
  const apiSecret = Deno.env.get("SOLAPI_API_SECRET") || "";
  const from = (Deno.env.get("SOLAPI_SENDER") || "").replace(/[^0-9]/g, "");
  if (!apiKey || !apiSecret || !from) {
    return { ok: false, status: 0, body: "solapi_secrets_missing" };
  }
  const date = new Date().toISOString();
  const salt = hex(crypto.getRandomValues(new Uint8Array(16)));
  const signature = await hmacSha256Hex(apiSecret, date + salt);
  const authorization =
    `HMAC-SHA256 apiKey=${apiKey}, date=${date}, salt=${salt}, signature=${signature}`;

  const res = await fetch("https://api.solapi.com/messages/v4/send", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: authorization,
    },
    body: JSON.stringify({
      message: {
        to: toKrLocal(to),
        from,
        text,
      },
    }),
  });
  const body = await res.text();
  return { ok: res.ok, status: res.status, body };
}

/** 발송 기록 — 실패해도 문자 발송 자체를 막지 않는다. */
async function logVerification(phone: string, result: string, meta: Record<string, unknown>) {
  const url = Deno.env.get("SUPABASE_URL");
  const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  if (!url || !serviceKey) return;
  const digits = phone.replace(/[^0-9]/g, "");
  const masked = digits.length >= 7
    ? `${digits.slice(0, 3)}-****-${digits.slice(-4)}`
    : "****";
  const row = {
    id: `otp_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
    phone_masked: masked,
    purpose: "signup",
    provider: "solapi",
    result,
    meta,
    expires_at: new Date(Date.now() + 3 * 60 * 1000).toISOString(),
  };
  try {
    await fetch(`${url}/rest/v1/phone_verifications`, {
      method: "POST",
      headers: {
        apikey: serviceKey,
        Authorization: `Bearer ${serviceKey}`,
        "Content-Type": "application/json",
        Prefer: "return=minimal",
      },
      body: JSON.stringify(row),
    });
  } catch (_e) {
    // 기록 실패는 삼킨다(문자 발송이 우선).
  }
}

Deno.serve(async (req: Request) => {
  if (req.method !== "POST") return new Response("method not allowed", { status: 405 });

  const rawBody = await req.text();
  const secret = Deno.env.get("SEND_SMS_HOOK_SECRET") || "";

  // 서명 검증 키가 설정돼 있으면 반드시 통과해야 한다.
  if (secret) {
    const valid = await verifyHookSignature(rawBody, req.headers, secret);
    if (!valid) {
      console.warn("send-sms-hook: invalid signature");
      return new Response(JSON.stringify({ error: "invalid_signature" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    }
  }

  let payload: { user?: { phone?: string }; sms?: { otp?: string } };
  try {
    payload = JSON.parse(rawBody);
  } catch (_e) {
    return new Response(JSON.stringify({ error: "invalid_json" }), {
      status: 400,
      headers: { "Content-Type": "application/json" },
    });
  }

  const phone = payload?.user?.phone || "";
  const otp = payload?.sms?.otp || "";
  if (!phone || !otp) {
    return new Response(JSON.stringify({ error: "missing_phone_or_otp" }), {
      status: 400,
      headers: { "Content-Type": "application/json" },
    });
  }

  const text = `[똑똑쌤] 인증번호 ${otp}\n3분 안에 입력해 주세요. 본인이 요청하지 않았다면 무시하세요.`;
  const sent = await sendSolapi(phone, text);

  // 실패 원인은 솔라피의 errorCode/errorMessage 만 짧게 남긴다(키·전화번호는 들어 있지 않다).
  let solapiError = "";
  if (!sent.ok && sent.body) {
    try {
      const parsed = JSON.parse(sent.body);
      solapiError = String(parsed.errorCode || parsed.code || "") + " " +
        String(parsed.errorMessage || parsed.message || "");
    } catch (_e) {
      solapiError = sent.body.slice(0, 120);
    }
  }

  await logVerification(phone, sent.ok ? "sent" : "failed", {
    status: sent.status,
    error: solapiError.slice(0, 200),
  });

  if (!sent.ok) {
    console.error("send-sms-hook: solapi failed", sent.status, sent.body.slice(0, 300));
    return new Response(JSON.stringify({ error: "sms_send_failed", status: sent.status }), {
      status: 502,
      headers: { "Content-Type": "application/json" },
    });
  }

  return new Response(JSON.stringify({ ok: true }), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
});
