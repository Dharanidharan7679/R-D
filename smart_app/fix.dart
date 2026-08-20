import 'dart:io';

void main() {
  final dir = Directory('lib');
  final files = dir.listSync(recursive: true).whereType<File>().where((f) => f.path.endsWith('.dart'));
  
  for (final file in files) {
    String content = file.readAsStringSync();
    String orig = content;
    
    // fix debugdebugPrint
    while(content.contains('debugdebugPrint')) {
      content = content.replaceAll('debugdebugPrint', 'debugPrint');
    }
    
    // fix empty withValues(alpha: )
    content = content.replaceAll('.withValues(alpha: )', '.withValues(alpha: 0.2)');
    
    // fix ai_prediction_page interpolation
    if (file.path.endsWith('ai_prediction_page.dart')) {
      content = content.replaceAll("'\\\$direction stress'", "'\\\$direction stress'");
    }
    
    // fix dashboard_screen import
    if (file.path.endsWith('dashboard_screen.dart')) {
      content = content.replaceAll("import 'package:flutter/foundation.dart';\nimport 'package:flutter/foundation.dart';", "import 'package:flutter/foundation.dart';");
      content = content.replaceAll("import 'package:flutter/foundation.dart';\n\nimport 'package:flutter/foundation.dart';", "import 'package:flutter/foundation.dart';");
    }
    
    // fix device_scan_screen multiple mounted
    content = content.replaceAll("if (!mounted) return;\n      if (!mounted) return;", "if (!mounted) return;");
    content = content.replaceAll("if (!mounted) return;\n          if (!mounted) return;", "if (!mounted) return;");
    
    // fix bluetooth_service systemDevices
    content = content.replaceAll("FlutterBluePlus.systemDevices", "FlutterBluePlus.systemDevices(const [])");
    // wait, if I did it twice it might be FlutterBluePlus.systemDevices(const [])(const [])
    content = content.replaceAll("FlutterBluePlus.systemDevices(const [])(const [])", "FlutterBluePlus.systemDevices(const [])");
    
    if (content != orig) {
      file.writeAsStringSync(content);
    }
  }
}
