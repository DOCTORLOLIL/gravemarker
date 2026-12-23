# מוסיף הרשאות, שם, שפות ואייקון לאפליקציית האייפון אחרי flutter create
import json, pathlib, plistlib, re, subprocess

R = pathlib.Path('ios/Runner')
LANGS = ['he', 'en', 'fr', 'ru', 'am']
TEXTS = {
    'NSLocationWhenInUseUsageDescription': {
        'he': 'Grave Marker משתמשת במיקום כדי להציג איפה אתם ולנווט אתכם עד הקבר.',
        'en': 'Grave Marker uses your location to show where you are and guide you to the grave.',
        'fr': 'Grave Marker utilise votre position pour vous situer et vous guider jusqu’à la tombe.',
        'ru': 'Grave Marker использует вашу геопозицию, чтобы показать, где вы находитесь, и провести вас к могиле.',
        'am': 'Grave Marker ያሉበትን ቦታ ለማሳየት እና ወደ መቃብሩ ለመምራት አካባቢዎን ይጠቀማል።',
    },
    'NSCameraUsageDescription': {
        'he': 'Grave Marker משתמשת במצלמה כדי שתוכלו לצלם מצבה ולהוסיף את התמונה.',
        'en': 'Grave Marker uses the camera so you can photograph a headstone and add the picture.',
        'fr': 'Grave Marker utilise l’appareil photo pour photographier une pierre tombale et ajouter l’image.',
        'ru': 'Grave Marker использует камеру, чтобы вы могли сфотографировать памятник и добавить снимок.',
        'am': 'Grave Marker የመቃብር ድንጋይ ፎቶ አንስተው እንዲያክሉ ካሜራውን ይጠቀማል።',
    },
    'NSPhotoLibraryUsageDescription': {
        'he': 'Grave Marker משתמשת בתמונות שלכם כדי שתוכלו לבחור תמונה של מצבה ולהוסיף אותה.',
        'en': 'Grave Marker uses your photos so you can choose a headstone picture to add.',
        'fr': 'Grave Marker utilise vos photos pour choisir l’image d’une pierre tombale à ajouter.',
        'ru': 'Grave Marker использует ваши фото, чтобы вы могли выбрать и добавить снимок памятника.',
        'am': 'Grave Marker የመቃብር ድንጋይ ፎቶ መርጠው እንዲያክሉ ፎቶዎችዎን ይጠቀማል።',
    },
}

# Info.plist
p = R / 'Info.plist'
d = plistlib.loads(p.read_bytes())
d['CFBundleDisplayName'] = d['CFBundleName'] = 'Grave Marker'
d['CFBundleLocalizations'] = LANGS
d['FlutterDeepLinkingEnabled'] = False  # הקישורים מטופלים ב-app_links
d['ITSAppUsesNonExemptEncryption'] = False  # רק HTTPS רגיל
for k, v in TEXTS.items():
    d[k] = v['en']
p.write_bytes(plistlib.dumps(d, sort_keys=False))

# הסברי ההרשאות בכל שפה
for lang in LANGS:
    f = R / f'{lang}.lproj' / 'InfoPlist.strings'
    f.parent.mkdir(exist_ok=True)
    f.write_text(''.join(f'"{k}" = "{v[lang]}";\n' for k, v in TEXTS.items()), encoding='utf-8')

# פרויקט Xcode
x = pathlib.Path('ios/Runner.xcodeproj/project.pbxproj')
s = x.read_text(encoding='utf-8')
if 'InfoPlist.strings' not in s:
    def once(old, new):
        global s
        assert old in s, f'missing in project.pbxproj: {old}'
        s = s.replace(old, new, 1)
    G, B = 'B0A1000000000000000000A0', 'B0A1000000000000000000B0'
    ids = {l: f'B0A1000000000000000000C{i}' for i, l in enumerate(LANGS)}
    once('/* End PBXBuildFile section */',
         f'\t\t{B} /* InfoPlist.strings in Resources */ = {{isa = PBXBuildFile; fileRef = {G} /* InfoPlist.strings */; }};\n/* End PBXBuildFile section */')
    once('/* End PBXFileReference section */', ''.join(
        f'\t\t{i} /* {l} */ = {{isa = PBXFileReference; lastKnownFileType = text.plist.strings; name = {l}; path = {l}.lproj/InfoPlist.strings; sourceTree = "<group>"; }};\n'
        for l, i in ids.items()) + '/* End PBXFileReference section */')
    once('/* End PBXVariantGroup section */',
         f'\t\t{G} /* InfoPlist.strings */ = {{\n\t\t\tisa = PBXVariantGroup;\n\t\t\tchildren = (\n'
         + ''.join(f'\t\t\t\t{i} /* {l} */,\n' for l, i in ids.items())
         + '\t\t\t);\n\t\t\tname = InfoPlist.strings;\n\t\t\tsourceTree = "<group>";\n\t\t};\n/* End PBXVariantGroup section */')
    once('/* Main.storyboard in Resources */,\n', f'/* Main.storyboard in Resources */,\n\t\t\t\t{B} /* InfoPlist.strings in Resources */,\n')
    once('/* Info.plist */,\n', f'/* Info.plist */,\n\t\t\t\t{G} /* InfoPlist.strings */,\n')
    once('\t\t\t\ten,\n\t\t\t\tBase,\n', ''.join(f'\t\t\t\t{l},\n' for l in LANGS) + '\t\t\t\tBase,\n')
s = re.sub(r'IPHONEOS_DEPLOYMENT_TARGET = [\d.]+;', 'IPHONEOS_DEPLOYMENT_TARGET = 15.0;', s)
s = s.replace('TARGETED_DEVICE_FAMILY = "1,2";', 'TARGETED_DEVICE_FAMILY = 1;')  # אייפון בלבד
x.write_text(s, encoding='utf-8')

# התראות מוצגות גם כשהאפליקציה פתוחה
a = R / 'AppDelegate.swift'
t = a.read_text(encoding='utf-8')
if 'UNUserNotificationCenter' not in t:
    line = '    return super.application(application, didFinishLaunchingWithOptions: launchOptions)'
    assert line in t, 'AppDelegate changed'
    t = t.replace(line, '    UNUserNotificationCenter.current().delegate = self\n' + line, 1)
    t = t.replace('import UIKit\n', 'import UIKit\nimport UserNotifications\n', 1)
    a.write_text(t, encoding='utf-8')

# אייקון בכל הגדלים (sips קיים בכל מק)
icons = R / 'Assets.xcassets/AppIcon.appiconset'
for e in json.loads((icons / 'Contents.json').read_text())['images']:
    n = round(float(e['size'].split('x')[0]) * int(e.get('scale', '1x')[0]))
    subprocess.run(['sips', '-z', str(n), str(n), 'assets/launcher/ios-1024.png', '--out', str(icons / e['filename'])],
                   check=True, stdout=subprocess.DEVNULL)
print('iOS patched')
