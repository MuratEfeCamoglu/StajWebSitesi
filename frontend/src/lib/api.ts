// Backend (FastAPI) istemcisi. Token tarayıcıda localStorage'da tutulur (ders projesi; httpOnly çerez sonraya).

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
const TOKEN_KEY = "staj_token";

export type Role = "ogrenci" | "komisyon" | "danisman";
export type AppStatus =
  | "TASLAK" | "YUKLENDI" | "ON_DENETIM_UYGUN" | "ON_DENETIM_HATALI"
  | "DUZELTME_ISTENDI" | "ONAYLANDI" | "BUROYA_GONDERILDI" | "OKUL_ONAYI_VERILDI"
  | "DEFTER_YUKLENDI" | "DEFTER_DUZELTME_ISTENDI" | "DEFTER_KABUL_EDILDI" | "TAMAMLANDI";
export type DocType = "EK1" | "EK2" | "EXCEL" | "ONAY_BELGESI" | "DEFTER" | "SICIL_FISI";
export type Verdict = "doğru" | "yanlış" | "belirsiz";

export interface User { id: number; email: string; ad_soyad: string; role: Role; ogrenci_no: string | null }
export interface Application {
  id: number; student_id: number; donem: string; ucretli: boolean; status: AppStatus;
  firma_adi: string; baslama_tarihi: string | null; bitis_tarihi: string | null;
  created_at: string; updated_at: string;
}
export interface DocumentInfo {
  id: number; doc_type: DocType; version: number; original_name: string; size: number; sha256: string;
  uploaded_at: string;
}
export interface History { old_status: AppStatus | null; new_status: AppStatus; actor_id: number; note: string; created_at: string }
export interface RuleResult { rule_no: number; title: string; verdict: Verdict; reason: string }
export interface AuditRun {
  id: number; document_id: number; source: string; created_at: string; overall: string; results: RuleResult[];
}
export interface Objection { id: number; run_id: number; rule_no: number; aciklama: string; created_at: string }
export interface StudentInfo { ad_soyad: string; ogrenci_no: string | null; email: string }
export interface ApplicationListItem extends Application {
  ogrenci: StudentInfo; denetlendi: boolean; hatali_maddeler: number[]; belirsiz_maddeler: number[]; itiraz_sayisi: number;
}
export interface Batch { id: number; recipient: string; delivery: "smtp" | "dosya"; created_at: string; application_ids: number[] }
export interface ApplicationDetail extends Application {
  ogrenci: StudentInfo; eksik_belgeler: DocType[]; documents: DocumentInfo[]; history: History[];
  son_denetim: AuditRun | null; itirazlar: Objection[]; defter: DefterInfo | null;
}

export interface PageNote { sayfa: number; ozet: string; dikkat: string | null }
export interface DefterSummary { source: string; created_at: string; genel_ozet: string | null; sayfalar: PageNote[]; error: string | null }
export interface DefterRevision {
  id: number; document_id: number; sayfalar: number[]; aciklama: string; created_at: string; resolved_document_id: number | null;
}
export interface DefterInfo {
  document_id: number; version: number; sayfa_sayisi: number; ozet: DefterSummary | null;
  acik_talep: DefterRevision | null; talepler: DefterRevision[];
}
export interface Transfer {
  application_id: number; ogrenci_no: string; ad_soyad: string; donem: string; firma: string;
  baslama: string; bitis: string; created_at: string;
}

export type Channel = "eposta" | "telegram";
export interface NotifySettings { channel: Channel; telegram_chat_id: string | null; email: string; telegram_bot_ready: boolean }
export interface NotificationItem {
  id: number; application_id: number | null; event: string; channel: Channel; subject: string; body: string;
  delivery: "bekliyor" | "smtp" | "telegram" | "dosya" | "hata" | "sistem"; error: string | null; created_at: string;
  sent_at: string | null; read_at: string | null;
}

export interface ApplicationForm {
  donem: string; ucretli: boolean; firma_adi: string; baslama_tarihi: string; bitis_tarihi: string; dogrulama: string;
}
/** EK-1 / EK-2 / EK-3 için sitede doldurulan bilgiler (TC ayrıca gönderilir, saklanmaz). */
export interface FormVerisi {
  uyruk: string; dogum_tarihi: string; telefon: string; onceki_stajlar: string;
  firma_adi: string; faaliyet_alani: string; firma_telefon: string; firma_faks: string; firma_eposta: string;
  calisan_sayisi: number; muhendis_sayisi: number; muhendis_alani: string; yurt_disi: boolean; cumartesi: boolean;
  baslama_tarihi: string; bitis_tarihi: string; staj_turu: string; staj_gun_sayisi: number;
  yetkili_ad_soyad: string; yetkili_unvan: string; yetkili_eposta: string; yetkili_telefon: string; onay_tarihi: string;
  vergi_no: string; sgk_no: string; vergi_dairesi: string; firma_adresi: string; banka: string; iban: string; ucret: number | null;
}
export interface OgrenciPanel {
  basvuru: ApplicationDetail | null; basvuru_sayisi: number; sicil_fisi_alindi: boolean; yapilacaklar: string[];
  onemli_tarihler: { ad: string; tarih: string }[]; son_bildirimler: NotificationItem[]; okunmamis: number;
}
export interface KomisyonPanel {
  toplam: number; durumlar: Record<AppStatus, number>; bekleyen_inceleme: number; eksik_evrak: number;
  buroya_gonderilecek: number; okul_onayi_bekleyen: number; defter_bekleyen: number; tamamlanmaya_hazir: number;
  chat_bekleyen: number; chat_inceleme: number; okunmamis: number;
}
export interface TopluAktarSonuc { tamamlanan: number[]; hatali: { application_id: number; neden: string }[] }
export interface Kaynak { ad: "yonerge" | "sss"; metin: string; ozel: boolean }
export interface Donem {
  egitim_yili: string; butunleme_bitis: string; guz_baslangic: string | null; en_erken_baslama: string;
  en_gec_bitis: string | null; ozel: boolean;
}
export interface Kullanici extends User { created_at: string }

export interface ChatReply { tur: "cevap" | "konu_disi" | "bilinmiyor"; yanit: string; soru_id: number | null }
export interface Bilgi {
  yonerge: string; sss: { soru: string; yanit: string }[]; takvim: string;
  belgeler: { dosya: string; ad: string; kaynak: string }[]; tatiller: Tatil[];
}
export interface Tatil { yil: number; tarih: string; ad: string; tur: "resmî" | "millî" | "dinî"; yarim_gun: boolean; kesin: boolean }
export type QuestionFilter = "acik" | "inceleme" | "yanitlanan";
export interface ChatQuestion {
  id: number; soru: string; yanit: string | null; sss: boolean; bot: boolean; onaylandi_at: string | null;
  created_at: string; answered_at: string | null;
  ogrenci: StudentInfo | null;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export const token = {
  get: () => (typeof window === "undefined" ? null : localStorage.getItem(TOKEN_KEY)),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

function errorText(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((d) => d?.msg ?? String(d)).join("; ");
  if (status === 413) return "Dosya çok büyük.";  // Vercel sınırı aşılınca yanıt JSON değildir
  return `İstek başarısız (${status}).`;
}

async function raw(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const t = token.get();
  if (t) headers.set("Authorization", `Bearer ${t}`);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, "Sunucuya ulaşılamadı. Backend çalışıyor mu?");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    if (res.status === 401) token.clear();
    throw new ApiError(res.status, errorText(body, res.status));
  }
  return res;
}

async function json<T>(path: string, init?: RequestInit): Promise<T> {
  return (await raw(path, init)).json() as Promise<T>;
}

export const api = {
  /** Ücretsiz Render boşta kalınca uyur; sonucu beklenmeyen bu istek onu uyandırır. */
  uyandir: () => { fetch(`${API_URL}/health`).catch(() => {}); },
  login: (email: string, password: string) =>
    json<{ token: string; role: Role }>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  register: (body: { email: string; password: string; ad_soyad: string; ogrenci_no: string; kvkk_onay: boolean }) =>
    json<{ token: string; role: Role }>("/auth/register", { method: "POST", body: JSON.stringify(body) }),
  me: () => json<User>("/auth/me"),
  list: (q?: string) => json<ApplicationListItem[]>(`/applications${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  /** Başvuru formundan önce: parola + TC kimlik no → tek kullanımlık doğrulama kodu (15 dk). */
  kimlikDogrula: (password: string, tc_kimlik_no: string) =>
    json<{ dogrulama: string; gecerlilik_dk: number }>("/auth/kimlik-dogrula", {
      method: "POST", body: JSON.stringify({ password, tc_kimlik_no }),
    }),
  create: (body: ApplicationForm) =>
    json<ApplicationDetail>("/applications", { method: "POST", body: JSON.stringify(body) }),
  panelOgrenci: () => json<OgrenciPanel>("/panel/ogrenci"),
  panelKomisyon: () => json<KomisyonPanel>("/panel/komisyon"),
  get: (id: number) => json<ApplicationDetail>(`/applications/${id}`),
  upload: (id: number, docType: DocType, file: File) => {
    const fd = new FormData();
    fd.append("doc_type", docType);
    fd.append("file", file);
    return json<ApplicationDetail>(`/applications/${id}/documents`, { method: "POST", body: fd });
  },
  /** Demo öğrenci: sıradaki belgeleri (imzalı EK-1/EK-2 ve Excel ya da staj defteri) hazır ekler. */
  demoBelgeler: (id: number) => json<ApplicationDetail>(`/applications/${id}/demo-belgeler`, { method: "POST" }),
  /** Demo öğrenci: tüm başvurularını siler, süreç baştan denenir. */
  demoSifirla: () => raw("/demo/sifirla", { method: "POST" }),
  /** Demo öğrenci: hazır doldurulmuş sicil fişi. */
  demoSicilFisi: (id: number) => json<ApplicationDetail>(`/applications/${id}/demo-belgeler/sicil-fisi`, { method: "POST" }),
  form: (id: number) => json<{ kayitli: boolean; veri: Partial<FormVerisi> }>(`/applications/${id}/form`),
  saveForm: (id: number, body: Record<string, unknown>) =>
    json<{ uyarilar: string[]; basvuru: ApplicationDetail }>(`/applications/${id}/form`, { method: "PUT", body: JSON.stringify(body) }),
  /** İmza ve kaşe için doldurulmuş PDF. */
  downloadForm: async (id: number, tur: "EK1" | "EK2", tc_kimlik_no: string) => {
    const res = await raw(`/applications/${id}/form/${tur}`, { method: "POST", body: JSON.stringify({ tc_kimlik_no }) });
    const url = URL.createObjectURL(await res.blob());
    Object.assign(document.createElement("a"), { href: url, download: `${tur === "EK1" ? "EK-1" : "EK-2"}_imzalanacak.pdf` }).click();
    setTimeout(() => URL.revokeObjectURL(url), 10_000);
  },
  /** Belgeyi yetkili istekle indirip yeni sekmede açar. */
  /** PDF'i gömülü göstermek için nesne URL'si (çağıran revokeObjectURL ile bırakır). Tür, yükleyenin bildirdiğine bırakılmaz. */
  documentUrl: async (appId: number, docId: number) =>
    URL.createObjectURL(new Blob([await (await raw(`/applications/${appId}/documents/${docId}/file`)).arrayBuffer()],
                                 { type: "application/pdf" })),
  /** Tarayıcıda gösterilemeyen belge (Excel): dosya olarak indirir. */
  downloadDocument: async (appId: number, docId: number, ad: string) =>
    saveBlob(await (await raw(`/applications/${appId}/documents/${docId}/file`)).blob(), ad),

  // --- Komisyon (Adım 5) ---
  decide: (id: number, karar: "onay" | "duzeltme", aciklama: string) =>
    json<ApplicationDetail>(`/applications/${id}/decision`, { method: "POST", body: JSON.stringify({ karar, aciklama }) }),
  rerunAi: (id: number) => json<AuditRun>(`/applications/${id}/audit/ai`, { method: "POST" }),
  uploadApproval: (id: number, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return json<ApplicationDetail>(`/applications/${id}/approval-document`, { method: "POST", body: fd });
  },
  settings: () => json<{ buro_eposta: string | null }>("/settings"),
  saveSettings: (buro_eposta: string) =>
    json<{ buro_eposta: string }>("/settings", { method: "PUT", body: JSON.stringify({ buro_eposta }) }),
  batches: () => json<Batch[]>("/batches"),
  createBatch: (application_ids: number[]) =>
    json<Batch>("/batches", { method: "POST", body: JSON.stringify({ application_ids }) }),
  downloadBatch: async (id: number) => {
    saveBlob(await (await raw(`/batches/${id}/file`)).blob(), `gonderim-${id}.xlsx`);
  },

  // --- Bildirimler (Adım 6) ---
  notifySettings: () => json<NotifySettings>("/notifications/settings"),
  saveNotifySettings: (channel: Channel, telegram_chat_id: string) =>
    json<NotifySettings>("/notifications/settings", {
      method: "PUT", body: JSON.stringify({ channel, telegram_chat_id: telegram_chat_id || null }),
    }),
  testNotification: () => json<NotificationItem>("/notifications/test", { method: "POST" }),
  notifications: () => json<NotificationItem[]>("/notifications"),
  unread: () => json<{ sayi: number }>("/notifications/okunmamis"),
  markRead: (ids?: number[]) =>
    json<{ sayi: number }>("/notifications/okundu", { method: "POST", body: JSON.stringify({ ids: ids ?? null }) }),

  // --- Defter + final (Adım 7) ---
  uploadDefter: (id: number, file: File) =>
    json<ApplicationDetail>(`/applications/${id}/defter`, { method: "POST", body: fileForm(file) }),
  uploadDefterPages: (id: number, file: File) =>
    json<ApplicationDetail>(`/applications/${id}/defter/pages`, { method: "POST", body: fileForm(file) }),
  requestDefterRevision: (id: number, sayfalar: number[], aciklama: string) =>
    json<ApplicationDetail>(`/applications/${id}/defter/revision`, {
      method: "POST", body: JSON.stringify({ sayfalar, aciklama }),
    }),
  rerunDefterSummary: (id: number) => json<DefterInfo>(`/applications/${id}/defter/summary`, { method: "POST" }),
  uploadSicilFisi: (id: number, file: File) =>
    json<ApplicationDetail>(`/applications/${id}/sicil-fisi`, { method: "POST", body: fileForm(file) }),
  acceptDefter: (id: number) => json<ApplicationDetail>(`/applications/${id}/defter/accept`, { method: "POST" }),
  complete: (id: number) => json<ApplicationDetail>(`/applications/${id}/complete`, { method: "POST" }),
  completeBatch: (application_ids: number[]) =>
    json<TopluAktarSonuc>("/transfers/batch", { method: "POST", body: JSON.stringify({ application_ids }) }),
  transfers: (donem?: string) => json<Transfer[]>(`/transfers${donem ? `?donem=${encodeURIComponent(donem)}` : ""}`),
  downloadTransfers: async (donem?: string) => {
    const blob = await (await raw(`/transfers.xlsx${donem ? `?donem=${encodeURIComponent(donem)}` : ""}`)).blob();
    saveBlob(blob, `tamamlanan-stajlar${donem ? `-${donem}` : ""}.xlsx`);
  },

  // --- Chatbot (Adım 8) ---
  ask: (soru: string) => json<ChatReply>("/chat", { method: "POST", body: JSON.stringify({ soru }) }),
  askPublic: (soru: string) => json<ChatReply>("/chat/genel", { method: "POST", body: JSON.stringify({ soru }) }),
  // --- Herkese açık staj sayfası ---
  bilgi: () => json<Bilgi>("/bilgi"),
  belgeUrl: (dosya: string) => `${API_URL}/bilgi/belge/${encodeURIComponent(dosya)}`,
  myQuestions: () => json<ChatQuestion[]>("/chat/sorularim"),
  chatQuestions: (durum: QuestionFilter, q?: string) =>
    json<ChatQuestion[]>(`/chat/sorular?durum=${durum}${q ? `&q=${encodeURIComponent(q)}` : ""}`),
  approveBotAnswer: (id: number) => json<ChatQuestion>(`/chat/sorular/${id}/onayla`, { method: "POST" }),
  answerQuestion: (id: number, yanit: string, sss_ekle: boolean) =>
    json<ChatQuestion>(`/chat/sorular/${id}/yanit`, { method: "POST", body: JSON.stringify({ yanit, sss_ekle }) }),

  // --- Ayarlar (komisyon) ---
  kaynaklar: () => json<Kaynak[]>("/ayarlar/kaynaklar"),
  saveKaynak: (ad: Kaynak["ad"], metin: string | null) =>
    json<Kaynak>(`/ayarlar/kaynaklar/${ad}`, { method: "PUT", body: JSON.stringify({ metin }) }),
  donemler: () => json<Donem[]>("/ayarlar/donemler"),
  saveDonem: (body: { egitim_yili: string; butunleme_bitis: string; guz_baslangic: string | null }) =>
    json<Donem[]>("/ayarlar/donemler", { method: "PUT", body: JSON.stringify(body) }),
  resetDonem: (egitim_yili: string) =>
    json<Donem[]>(`/ayarlar/donemler/${encodeURIComponent(egitim_yili)}`, { method: "DELETE" }),
  kullanicilar: () => json<Kullanici[]>("/ayarlar/kullanicilar"),
  createKullanici: (body: { email: string; ad_soyad: string; role: "komisyon" | "danisman"; password: string }) =>
    json<Kullanici>("/ayarlar/kullanicilar", { method: "POST", body: JSON.stringify(body) }),
  setRol: (id: number, role: "komisyon" | "danisman") =>
    json<Kullanici>(`/ayarlar/kullanicilar/${id}`, { method: "PUT", body: JSON.stringify({ role }) }),
};

function fileForm(file: File): FormData {
  const fd = new FormData();
  fd.append("file", file);
  return fd;
}

function saveBlob(blob: Blob, ad: string) {
  const url = URL.createObjectURL(blob);
  Object.assign(document.createElement("a"), { href: url, download: ad }).click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export function homeFor(role: Role): string {
  return role === "komisyon" ? "/komisyon" : role === "danisman" ? "/danisman" : "/basvurular";
}
