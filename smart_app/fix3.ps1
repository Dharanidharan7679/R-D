$dash = Get-Content 'lib/screens/dashboard_screen.dart' -Raw
$dash = $dash -replace 'DateTime // _lastFirebasePush', '// DateTime? _lastFirebasePush'
$dash = $dash -replace 'debugPrint\(metrics\);', 'debugPrint(metrics.toString());'
Set-Content 'lib/screens/dashboard_screen.dart' -Value $dash -Encoding UTF8

$scan = Get-Content 'lib/screens/device_scan_screen.dart' -Raw
$scan = $scan -replace 'ScaffoldMessenger\.of\(context\)\.showSnackBar\(', 'if (!mounted) return; ScaffoldMessenger.of(context).showSnackBar('
$scan = $scan -replace 'Navigator\.pushReplacement\(context', 'if (!mounted) return; Navigator.pushReplacement(context'
$scan = $scan -replace 'if \(!mounted\) return;\s*if \(!mounted\) return;\s*ScaffoldMessenger', 'if (!mounted) return; ScaffoldMessenger'
$scan = $scan -replace 'if \(!mounted\) return;\s*if \(!mounted\) return;\s*Navigator', 'if (!mounted) return; Navigator'
Set-Content 'lib/screens/device_scan_screen.dart' -Value $scan -Encoding UTF8
