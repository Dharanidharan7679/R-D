import os, re

def replace_in_file(path, old, new):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        if old in content:
            content = content.replace(old, new)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
    except Exception as e:
        pass

for root, _, files in os.walk('lib'):
    for file in files:
        if file.endswith('.dart'):
            path = os.path.join(root, file)
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            original = content
            
            if 'print(' in content:
                content = content.replace('print(', 'debugPrint(')
                if 'package:flutter/foundation.dart' not in content:
                    content = "import 'package:flutter/foundation.dart';\n" + content
                    
            content = re.sub(r'\.withOpacity\((.*?)\)', r'.withValues(alpha: \1)', content)
            
            if content != original:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)

replace_in_file('lib/screens/dashboard_screen.dart', 'int? _liveDistance;', '// int? _liveDistance;')
replace_in_file('lib/screens/dashboard_screen.dart', 'DateTime? _lastFirebasePush;', '// DateTime? _lastFirebasePush;')
replace_in_file('lib/screens/dashboard_screen.dart', '_lastFirebasePush = DateTime.now();', '// _lastFirebasePush = DateTime.now();')
replace_in_file('lib/screens/dashboard_screen.dart', 'services.length == 0', 'services.isEmpty')

replace_in_file('lib/screens/device_scan_screen.dart', 'Navigator.pushReplacement(', 'if (!mounted) return;\n      Navigator.pushReplacement(')
replace_in_file('lib/screens/device_scan_screen.dart', 'ScaffoldMessenger.of(context)', 'if (!mounted) return;\n      ScaffoldMessenger.of(context)')
replace_in_file('lib/screens/device_scan_screen.dart', 'if (!mounted) return;\n      if (!mounted) return;', 'if (!mounted) return;')

replace_in_file('lib/services/bluetooth_service.dart', 'StreamSubscription<List<ScanResult>>? _scanSubscription;', '// StreamSubscription<List<ScanResult>>? _scanSubscription;')
replace_in_file('lib/services/bluetooth_service.dart', 'FlutterBluePlus.connectedSystemDevices', 'FlutterBluePlus.systemDevices')

replace_in_file('lib/ai_prediction_page.dart', \"'\ stress'\", \"'\ stress'\")
