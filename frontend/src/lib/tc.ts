/** Başvuru öncesi doğrulanan TC kimlik no: yalnız bellekte, form sayfasına taşımak için. Sayfa yenilenince silinir. */
let deger = "";
export const dogrulananTc = {
  get: () => deger,
  set: (tc: string) => { deger = tc; },
};
