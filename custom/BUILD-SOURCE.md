# MertegeDestek kaynak adayı

Bu dosya kaynak ve derleme tarifidir. Belirli bir EXE sürümünün test kapsamı, SHA256 özeti ve kabul durumu o sürümün ayrı yayımlama kaydında belirtilir; kaynak arşivi tek başına çalışma kabulü değildir.

Bu arşiv RustDesk kaynak ağacının değiştirilmiş çalışma dosyalarını ve mevcut laboratuvar derleme betiklerini içerir. Gerçek cihaz profili, parola, token, sunucu özel anahtarı veya VM diski içermez. LICENSE dosyaları kaynak ağacında korunur. Alt modül dosyaları kendi dizinlerinde yer alır; kaynak bağımlılıklarının sürümleri Cargo.lock ve pubspec.lock ile sabitlenmiştir.

Sabit kaynaklar:

- RustDesk: c8fcee54fa301850cbe22190e0c2dc38ba4f67bf
- hbb_common: 4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae
- vcpkg: 9e593bb18ea69cc5095e012465dcd675a822ed0d
- Rust/Cargo: 1.75.0, x86_64-pc-windows-msvc; rustfmt bileşeni
- Flutter: köprü için 3.22.3; Windows arayüzü için 3.24.5 ve sabitlenmiş vendor engine
- flutter_rust_bridge_codegen 1.80.1; cargo-expand 1.0.95
- Python 3.11.9; VS2022 Build Tools C++ x64 ve SDK22621; LLVM15.0.6

Mevcut derleme düzeni C:\MertegeLab yolunu kullanır. Betikler yalnız MERTEGE-LAB adlı tek kullanımlık Windows misafirinde çalışacak şekilde sınırlandırılmıştır. Gerçek müşteri veya operatör bilgisayarında çalıştırılmamalıdır. Derleme için sabit kaynak commit'i ve alt modülleri Git ile bu dizine alınır, arşivin source/ altındaki çalışma dosyaları aynı ağacın üzerine uygulanır. Bu yöntem Build-Lab.ps1'in Git commit ve dosya özeti denetimlerini korur; arşivde .git geçmişi bulunmaz.

Araçların indirilmesi/kurulması Provision-Lab.ps1 ile; doğrulanmış kaynak üstünden derleme Build-Lab.ps1 ile; tek portable dosya oluşturma package-portable.ps1 ile belgelenmiştir. Provision betiğinin ihtiyaç duyduğu medya dosyaları bu kaynak arşivinin parçası değildir; medya/provision manifestleri ayrıca sağlanır. Otomatik ortam hazırlama için betiklerdeki dizin düzeni korunmalıdır.

Build-Lab.ps1 yazılım codec bağımlılıklarını derler, kilitli Flutter paketlerini alır, köprü kaynaklarını üretir, Rust DLL ve Windows Flutter arayüzünü derler. Ardından package-portable.ps1 iç çalıştırılabilir dosyayı MertegeDestek.exe adıyla paketler. İlk açılış ayarları yalnız yeni MertegeDestek profilini oluşturur; RustDesk profilinden veri aktarmaz. İmzalı yapılandırma doğrulaması değiştirilmemiştir.

Bir derlemenin başarıyla bitmesi kabul değildir. Özel ID, onay öncesi erişim engeli, onay sonrası görüntü/girdi, mevcut stock oturumunun ve dosyalarının korunması, çıkış ve tekrar bağlantı reddi ayrı laboratuvar kanıtı gerektirir. Gerçek kayıtlı parola ile yeniden bağlantı testi yapılmadıysa sentetik alan koruma testi bunun yerine sunulmaz. İmzasız bir derleme vendor imzalı olarak sunulmaz.

Mertege-Destek-Baglan.html operatör için yerel bir ID formudur. Normal ve relay bağlantıları, özel sunucu/açık anahtar içeren RustDesk URI üretir; sunucu ayarını değiştiren bir yapılandırma içe aktarma işlemi yapmaz. Stock istemci ile özel ID bağlantısının çalışma kabulü ayrıca verilmelidir.

Doğrudan laboratuvar derlemesi için kaynak ve alt modüllerin sabit Git commitleri C:\MertegeLab\source altında hazır olmalıdır. `source/` çalışma dosyaları bu Git ağacına kopyalanır. `custom/package-portable.ps1`, C:\MertegeLab\package-portable.ps1 yoluna; `build-lab/source-overlay-manifest.json`, C:\MertegeLab\source-overlay-manifest.json yoluna; `build-lab/provision-media/Build-Lab.ps1`, C:\MertegeLab\Build-Lab.ps1 yoluna konur. Araçlar yukarıdaki sabit sürümlerle hazırlandıktan sonra Build-Lab.ps1 yalnız bu tek kullanımlık misafirde çalıştırılır. Run-Build-When-Ready.ps1, ayrıca overlays/ dizin düzenini kullanan mevcut laboratuvar otomasyonudur; doğrudan Build-Lab.ps1 çağrısı için zorunlu değildir. Medya özetleri build-lab/provision-media/asset-hashes.json dosyasındadır.

Koruma ölçüm betikleri gerçek profilleri içe aktarmaz. Seed-Lab-Fixture.ps1 yalnız iki laboratuvar bilgisayar adını kabul eder ve var olan bir eş kaydını asla ezmez. İçindeki parola baytları gerçek bir girişe karşılık gelmeyen açık sentetik test verisidir. Capture-Coexistence.ps1 dosya/süreç/bağlantı özetlerini, capture-profile-fields.py TOML alanlarının değerleri yerine SHA256 özetlerini alır. compare-coexistence.py dosya ve süreç farklarını raporlar; onay, görüntü/girdi veya çıkış akışını onaylamaz.

Arayüz revizyonu4 yalnız MertegeDestek için kalıcı kurulum önerisini, parola alanını ve dışarı bağlantı panelini kaldırır; ID paylaşma/onay/çıkış adımlarını gösterir. Standart RustDesk arayüzü aynı kalır. Rebuild-Support-UI.ps1, daha önce derlenmiş sabit Rust DLL üzerine bu Dart arayüzünü tekrar derler ve ayrı output-r4 dizininde paketler. Bu betik kaynak/overlay doğrulamasını korur.

Sentetik kayıt önce standart istemci tarafından bir kez okunup kendi yerel biçimine dönüştürülmelidir; koruma baz çizgisi bundan sonra alınır. Ham örnek parola baytları ilk yüklemede standart istemcinin kendisi tarafından şifrelenebilir ve varsayılan alanlar eklenebilir. Bu ilk dönüşüm veri kaybı sayılmaz; sonraki destek oturumunda yerel biçimdeki alanların/dosyanın aynı kalması ayrıca kontrol edilir. Bu ölçüm gerçek kayıtlı parola ile oturum açma testi yerine geçmez.
