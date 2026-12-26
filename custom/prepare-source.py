"""Prepare an independently named source build; never modify signed stock EXEs."""
from pathlib import Path
import subprocess,hashlib,json
root=Path(__file__).parent
src=root/'upstream-1.5.5'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=src,text=True).strip()=='c8fcee54fa301850cbe22190e0c2dc38ba4f67bf'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=src/'libs/hbb_common',text=True).strip()=='4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae'
changes=[(src/'libs/hbb_common/src/config.rs','RwLock::new("RustDesk".to_owned())','RwLock::new("MertegeDestek".to_owned())'),(src/'libs/portable/src/main.rs','const APP_PREFIX: &str = "rustdesk";','const APP_PREFIX: &str = "mertegedestek";')]
for p,old,new in changes:
 s=p.read_text()
 if new not in s:
  assert s.count(old)==1,(p,s.count(old));p.write_text(s.replace(old,new))
config_path=src/'libs/hbb_common/src/config.rs'
body=config_path.read_text()
marker='    fn get_auto_id() -> Option<String> {\n'
independent_id='''        // The temporary support client must not reuse the installed client's MAC-based ID.
        // Its first ID is stored only in the separate MertegeDestek profile.
        if *APP_NAME.read().unwrap() == "MertegeDestek" {
            return Some(rand::thread_rng().gen_range(1_000_000_000..2_000_000_000).to_string());
        }
'''
if independent_id not in body:
 assert body.count(marker)==1
 body=body.replace(marker,marker+independent_id)
load_marker='''    fn load() -> Config2 {
        let mut config = Config::load_::<Config2>("2");
        let mut store = false;
'''
support_load='''    fn load() -> Config2 {
        let support_first_run = *APP_NAME.read().unwrap() == "MertegeDestek";
        let support_first_run = support_first_run && !Self::file().exists();
        let mut config = Config::load_::<Config2>("2");
        let mut store = false;
        // Seed only this independently named client's new profile. Never import or
        // change an installed RustDesk profile or its remembered credentials.
        if support_first_run {
            for (key, value) in [
                ("custom-rendezvous-server", "rustdesk.mertege.cloud"),
                ("relay-server", "rustdesk.mertege.cloud:21117"),
                ("key", "+BSZqcXLNV9B7oUt6SDhRYH0WsEEA89Kqbryr7WtcGQ="),
                ("approve-mode", "click"),
                ("direct-server", "N"),
                ("enable-lan-discovery", "N"),
            ] {
                config.options.insert(key.to_owned(), value.to_owned());
            }
            store = true;
        }
'''
if support_load not in body:
 assert body.count(load_marker)==1
 body=body.replace(load_marker,support_load)
config_path.write_text(body)
for rel in ['libs/portable/src/main.rs','src/privacy_mode/win_topmost_window.rs']:
 p=src/rel;body=p.read_text()
 if 'RuntimeBroker_rustdesk.exe' in body:p.write_text(body.replace('RuntimeBroker_rustdesk.exe','RuntimeBroker_mertegedestek.exe'))
 else:assert 'RuntimeBroker_mertegedestek.exe' in body
tabs=src/'flutter/lib/desktop/widgets/tabbar_widget.dart'
body=tabs.read_text()
if "import 'dart:io' show exit;" not in body:
 assert body.count("import 'dart:async';")==1
 body=body.replace("import 'dart:async';","import 'dart:async';\nimport 'dart:io' show exit;")
old_close='    mainWindowClose() async => await windowManager.hide();'
new_close='''    mainWindowClose() async {
      // Closing the temporary Windows support client must end its session,
      // rather than leave an invisible listener in the notification area.
      if (isWindows && bind.mainGetAppNameSync() == 'MertegeDestek') {
        await windowManager.destroy();
        exit(0);
      }
      await windowManager.hide();
    }'''
if new_close not in body:
 assert body.count(old_close)==1
 body=body.replace(old_close,new_close)
tabs.write_text(body)
home=src/'flutter/lib/desktop/pages/desktop_home_page.dart'
body=home.read_text()
old="      if (!isOutgoingOnly) buildPasswordBoard(context),"
new="      if (!isOutgoingOnly && bind.mainGetAppNameSync() != 'MertegeDestek') buildPasswordBoard(context),"
if new not in body:
 assert body.count(old)==1
 body=body.replace(old,new)
marker='  buildRightPane(BuildContext context) {\n'
support_ui="""    if (isWindows && bind.mainGetAppNameSync() == 'MertegeDestek') {
      return Padding(
        padding: const EdgeInsets.all(32),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('Mertege Destek', style: Theme.of(context).textTheme.headlineMedium),
          const SizedBox(height: 24),
          const Text('1. Soldaki ID numarasını destek ekibine iletin.\\n\\n'
              '2. Bağlantı isteği geldiğinde kişiyi kontrol edip Onayla / Accept düğmesine basın.\\n\\n'
              'Yalnızca güvendiğiniz destek isteğini onaylayın. Kalıcı parola girmeniz veya kurulum yapmanız gerekmez.\\n\\n'
              'Görüşme bitince bu pencereyi X ile kapatın. Destek bağlantısı sonlanır.'),
          const Spacer(),
          OnlineStatusWidget(),
          const SizedBox(height: 12),
        ]),
      );
    }
"""
if support_ui not in body:
 assert body.count(marker)==1
 body=body.replace(marker,marker+support_ui)
marker='  Widget buildHelpCards(String updateUrl) {\n'
hide_install="""    // The temporary support client never recommends persistent installation.
    if (isWindows && bind.mainGetAppNameSync() == 'MertegeDestek') {
      return systemError.isNotEmpty
          ? buildInstallCard('', systemError, '', () {})
          : const Offstage();
    }
"""
if hide_install not in body:
 assert body.count(marker)==1
 body=body.replace(marker,marker+hide_install)
home.write_text(body)

assert 'sign::verify(&data, &pk)' in (src/'src/common.rs').read_text()
for p,_,_ in changes:assert p.exists()
(root/'common-appname.patch').write_bytes(subprocess.check_output(['git','diff','--','src/config.rs'],cwd=src/'libs/hbb_common'))
(root/'application-namespace.patch').write_bytes(subprocess.check_output(['git','diff','--','libs/portable/src/main.rs','src/privacy_mode/win_topmost_window.rs','flutter/lib/desktop/widgets/tabbar_widget.dart','flutter/lib/desktop/pages/desktop_home_page.dart'],cwd=src))
(root/'portable-prefix.patch').write_bytes(subprocess.check_output(['git','diff','--','libs/portable/src/main.rs'],cwd=src))
receipt={'upstream':'c8fcee54fa301850cbe22190e0c2dc38ba4f67bf','common':'4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae','app_name':'MertegeDestek','windows_profile':'%APPDATA%/MertegeDestek/config/MertegeDestek2.toml','main_ipc':r'\\.\pipe\MertegeDestek\query','signature_verification_unchanged':True,'inner_executable_required':'MertegeDestek.exe','additional_private_helper_name':'RuntimeBroker_mertegedestek.exe','compiled':False,'coexistence_tested':False,'patches':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [root/'common-appname.patch',root/'portable-prefix.patch']}}
receipt['initial_id']='Independent random numeric ID, persisted only in MertegeDestek profile; stock MAC-based ID unchanged'
receipt['first_launch']='Compiled first-run seeding for the new MertegeDestek profile only; no external customer key entry. Release signing guard retained.'
receipt['window_close']='Windows MertegeDestek main window close exits its own process; stock RustDesk hide behavior unchanged. Runtime exit test pending.'
receipt['patches']['application-namespace.patch']=hashlib.sha256((root/'application-namespace.patch').read_bytes()).hexdigest()
(root/'source-preparation.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt))
