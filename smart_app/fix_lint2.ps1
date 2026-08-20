$dash = Get-Content 'lib/screens/dashboard_screen.dart' -Raw
$dash = $dash -replace 'int\? _liveDistance;', '// int? _liveDistance;'
$dash = $dash -replace 'DateTime\? _lastFirebasePush;', '// DateTime? _lastFirebasePush;'
$dash = $dash -replace '_lastFirebasePush = DateTime\.now\(\);', '// _lastFirebasePush = DateTime.now();'
$dash = $dash -replace 'services\.length == 0', 'services.isEmpty'
Set-Content 'lib/screens/dashboard_screen.dart' -Value $dash -Encoding UTF8

$scan = Get-Content 'lib/screens/device_scan_screen.dart' -Raw
$scan = $scan -replace 'Navigator\.pushReplacement\(', 'if (!mounted) return; Navigator.pushReplacement('
$scan = $scan -replace 'ScaffoldMessenger\.of\(context\)', 'if (!mounted) return; ScaffoldMessenger.of(context)'
$scan = $scan -replace 'if \(!mounted\) return;\s*if \(!mounted\) return;', 'if (!mounted) return;'
Set-Content 'lib/screens/device_scan_screen.dart' -Value $scan -Encoding UTF8

$blue = Get-Content 'lib/services/bluetooth_service.dart' -Raw
$blue = $blue -replace 'StreamSubscription<List<ScanResult>>\? _scanSubscription;', '// StreamSubscription<List<ScanResult>>? _scanSubscription;'
$blue = $blue -replace 'FlutterBluePlus\.connectedSystemDevices', 'FlutterBluePlus.systemDevices'
Set-Content 'lib/services/bluetooth_service.dart' -Value $blue -Encoding UTF8

$ai = Get-Content 'lib/ai_prediction_page.dart' -Raw
$ai = $ai -replace "'$direction stress'", "'$direction stress'"
Set-Content 'lib/ai_prediction_page.dart' -Value $ai -Encoding UTF8
