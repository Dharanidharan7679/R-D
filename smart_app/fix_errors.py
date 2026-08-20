import os

for root, _, files in os.walk('lib'):
    for file in files:
        if file.endswith('.dart'):
            path = os.path.join(root, file)
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            new_content = content
            while 'debugdebugPrint' in new_content:
                new_content = new_content.replace('debugdebugPrint', 'debugPrint')
            
            # fix systemDevices
            if 'FlutterBluePlus.systemDevices' in new_content and 'FlutterBluePlus.systemDevices(' not in new_content:
                new_content = new_content.replace('FlutterBluePlus.systemDevices', 'FlutterBluePlus.systemDevices([])')
                
            # fix interpolation in ai_prediction_page.dart
            if file == 'ai_prediction_page.dart':
                new_content = new_content.replace(\"'\ stress'\", '\"\ stress\"')
                
            if new_content != content:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
