import os, re
for root, _, files in os.walk('lib'):
    for file in files:
        if file.endswith('.dart'):
            path = os.path.join(root, file)
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            if 'print(' in content:
                content = content.replace('print(', 'debugPrint(')
                if 'package:flutter/foundation.dart' not in content:
                    content = "import 'package:flutter/foundation.dart';\n" + content
            content = re.sub(r'\.withOpacity\((.*?)\)', r'.withValues(alpha: \1)', content)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)

dash = 'lib/screens/dashboard_screen.dart'
with open(dash, 'r', encoding='utf-8') as f:
    c = f.read()
c = c.replace('int? _liveDistance;', '// int? _liveDistance;')
c = c.replace('DateTime? _lastFirebasePush;', '// DateTime? _lastFirebasePush;')
c = c.replace('_lastFirebasePush = DateTime.now();', '// _lastFirebasePush = DateTime.now();')
c = c.replace('if (services.length == 0)', 'if (services.isEmpty)')
with open(dash, 'w', encoding='utf-8') as f:
    f.write(c)

scan = 'lib/screens/device_scan_screen.dart'
with open(scan, 'r', encoding='utf-8') as f:
    c = f.read()
c = c.replace('Navigator.pushReplacement(', 'if (!mounted) return;\n      Navigator.pushReplacement(')
c = c.replace('ScaffoldMessenger.of(context)', 'if (!mounted) return;\n      ScaffoldMessenger.of(context)')
c = c.replace('if (!mounted) return;\n      if (!mounted) return;', 'if (!mounted) return;')
with open(scan, 'w', encoding='utf-8') as f:
    f.write(c)

blue = 'lib/services/bluetooth_service.dart'
with open(blue, 'r', encoding='utf-8') as f:
    c = f.read()
c = c.replace('StreamSubscription<List<ScanResult>>? _scanSubscription;', '// StreamSubscription<List<ScanResult>>? _scanSubscription;')
c = c.replace('FlutterBluePlus.connectedSystemDevices', 'FlutterBluePlus.systemDevices')
with open(blue, 'w', encoding='utf-8') as f:
    f.write(c)

ai = 'lib/ai_prediction_page.dart'
with open(ai, 'r', encoding='utf-8') as f:
    c = f.read()
c = c.replace(\"' stress'\", \"'\ stress'\") 
with open(ai, 'w', encoding='utf-8') as f:
    f.write(c)
