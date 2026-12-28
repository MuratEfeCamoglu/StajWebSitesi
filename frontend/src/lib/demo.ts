/** Demo hesapları (backend `python -m app.seed`) ve demo öğrencinin hazır başvuru bilgileri. Hepsi sahte. */
export const DEMO_HESAPLAR = [
  { label: "Öğrenci", email: "ogrenci@ornek.edu.tr" },
  { label: "Komisyon", email: "komisyon@ornek.edu.tr" },
  { label: "Danışman", email: "danisman@ornek.edu.tr" },
];
export const DEMO_PAROLA = "demo1234";

const DEMO_BASVURU = {
  tc: "10000000146", parola: DEMO_PAROLA, donem: "2026-27", firma: "Örnek Yazılım Teknolojileri A.Ş.",
  baslama: "2027-08-02", bitis: "2027-08-27",
};

/** Demo öğrenciyse forma yazılacak bilgiler, değilse undefined. Kalan form alanları API'den dolu gelir. */
export const demoBasvuru = (email?: string) => (email === DEMO_HESAPLAR[0].email ? DEMO_BASVURU : undefined);
