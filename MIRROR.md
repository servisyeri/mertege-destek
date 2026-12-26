# Kaynak ve ayna yönü

Ana depo: https://git.mertege.cloud/platform/mertege-destek

Ayna: https://github.com/servisyeri/mertege-destek

Yerel `origin` Gitea’yı, `github` GitHub aynasını gösterir. Geliştirme ve inceleme
Gitea’da yapılır; GitHub doğrudan geliştirme veya otomatik dağıtım kaynağı değildir.
İlk kaynak geçmişi korunarak Gitea’ya aktarıldı; repo geçmişi sıfırlanmadı.

## Mevcut eşitleme

Bu deponun otomatik aynalama servisi kurulmadı. Bu geçişte yalnız `main` açık
refspec ile, force veya silme kullanmadan elle eşitlendi. Bu tek seferlik eşitlik
sürekli yedekleme/otomatik senkronizasyon kabulü değildir.

Yetkili yayıncı önce Gitea kabul edilen kaynağını ve GitHub önceki reflerini
karşılaştırır; yalnız ancestor tabanlı fast-forward olduğunda ana dalı eşitler:

```sh
git fetch origin
git fetch github
git merge-base --is-ancestor github/main origin/main
git push github refs/remotes/origin/main:refs/heads/main
git ls-remote origin refs/heads/main
git ls-remote github refs/heads/main
```

GitHub’da farklı commit veya ilave ref görülürse durup inceleyin; zorlamayın.
Taglar ancak hedef adı ve exact commit doğrulanarak ayrı açık refspec ile
eklenir. `--mirror`, `--force`, `--prune` ve boş kaynaklı silme refspec’i
kullanılmaz. Kaynaktan silinen bir ref aynadan kendiliğinden silinmez.
Kimlik bilgilerini uzak depo URL’sine veya bu dosyaya yazmayın.

CI taslağı `ci/drafts/source-integrity.yml` içinde devre dışıdır; Gitea veya
GitHub üzerinde çalışan Windows build/imzalama hattı olduğu anlamına gelmez.
