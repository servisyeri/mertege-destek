# Mertege Destek

**Ana kaynak:** https://git.mertege.cloud/platform/mertege-destek

**GitHub aynası:** https://github.com/servisyeri/mertege-destek

Değişiklikler, inceleme ve sürüm hazırlığı Gitea ana deposunda yürütülür. GitHub
kopyası dağıtım/erişim aynasıdır; ana geliştirme veya dağıtım yetkisi oluşturmaz.
Bu yeni depo için otomatik eşitleme henüz etkin değildir.

RustDesk tabanlı, kullanıcı onaylı geçici Windows destek istemcisi.
RustDesk upstream: https://github.com/rustdesk/rustdesk
Bu proje RustDesk tarafından yayımlanan veya imzalanan resmî istemci değildir.

## Durum

R6b / 1.5.5.75 kaynak adayı. Yerel laboratuvar derlemesi imzasızdır; üretim kabulü
ve imza başvurusu tamamlanmadı. Bu depoda EXE veya kalıcı erişim parolası yoktur.
Müşteri girişi: https://mertege.cloud/destek.php
Canlı indirme farklı, önceki bir önizleme olabilir; bu kaynak adayının yayımlandığı
anlamına gelmez.

## Kaynak ve derleme

- `source/`: sabitlenmiş RustDesk 1.5.5 tabanına uygulanmış temel istemci değişiklikleri.
- `branding-r6-overlay/`: son 1.5.5.75 marka/metaveri değişiklikleri ve özetleri.
- `custom/BUILD-SOURCE.md`, `custom/BUILD-SOURCE-R6.md`: araç sürümleri ve derleme tarifi.
- `build-lab/`: Windows laboratuvar reçeteleri; mevcut betikler MERTEGE-LAB ile sınırlıdır.
- `SOURCE-FILES-SHA256.json`: kaynak arşivindeki 1209 dosyanın bütünlük listesi.

Tam kaynak arşivi SHA256:
`e8418cda2e884977632b6ed415b0614bfea08e524c8d21536fec778037017822`

`python3 ci/verify_source.py` arşiv dosyalarını ve R6b overlay eşleşmesini denetler.
CI taslağı `ci/drafts/source-integrity.yml` konumunda devre dışıdır. Mevcut yayın
oturumunda workflow yetkisi bulunmadığından etkin GitHub Actions kontrolü yoktur.
Taslak Windows EXE derlemez, oturum sınamaz ve dosya imzalamaz.
Bağımsız Windows derleme ve imzalama hattı henüz hazır değildir.

## Erişim ve kaldırma

Geçici destek: aç, ID paylaş, gelen destek yetkilisini kontrol et ve onayla. Ana
pencereyi X ile kapatmak geçici desteği sonlandırır. Yönetici işlemleri yerel
Windows UAC onayı gerektirebilir. Katılımsız erişim ayrı kurulum ve kalıcı parola
gerektirir; bu paket bunu kendiliğinden kurmaz.

Kurulu RustDesk'in profilini veya hizmetini silmeyin. MertegeDestek ayrı profil
alanı kullanır; bu kaynak adayını ikinci kalıcı hizmet olarak kurmayın. Oturum
bittikten sonra taşınabilir indirme dosyası Geri Dönüşüm Kutusu'na taşınabilir;
otomatik profil temizliği yoktur.

## Lisans ve atıflar

GNU AGPLv3 metni `LICENSE` ve `source/LICENCE` içinde; bağımlılık lisansları kendi
dizinlerinde korunur. Upstream telif bildirimleri korunmuştur. Marka kullanımı veya
üçüncü taraf hizmetler için bu belge ek yetki vermez.

Bu depo yalnız istemci kaynak yayınıdır; özel altyapı, görev geçmişi ve cihaz
profilleri içermez. Kaynaklar ilgili lisanslarıyla sunulur, garanti verilmez.
