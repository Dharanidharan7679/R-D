import os

for root, _, files in os.walk('lib'):
    for file in files:
        if file.endswith('.dart'):
            path = os.path.join(root, file)
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            orig = content
            content = content.replace('debugdebugPrint', 'debugPrint')
            content = content.replace('.withValues(alpha: )', '.withValues(alpha: 0.2)')
            content = content.replace(\"'\ stress'\", \"'\ stress'\")
            content = content.replace(\"import 'package:flutter/foundation.dart';\nimport 'package:flutter/foundation.dart';\", \"import 'package:flutter/foundation.dart';\")
            
            # device_scan_screen.dart double mounted checks
            content = content.replace('if (!mounted) return;\n      if (!mounted) return;', 'if (!mounted) return;')
            
            if content != orig:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
