Get-ChildItem -Path "lib" -Filter "*.dart" -Recurse | ForEach-Object {
    $content = Get-Content $_.FullName -Raw
    $changed = $false
    
    if ($content -match "print\(") {
        $content = $content -replace "print\(", "debugPrint("
        if ($content -notmatch "package:flutter/foundation.dart") {
            $content = "import 'package:flutter/foundation.dart';
" + $content
        }
        $changed = $true
    }
    
    if ($content -match "\.withOpacity\(") {
        $content = [regex]::Replace($content, "\.withOpacity\((.*?)\)", ".withValues(alpha: $1)")
        $changed = $true
    }
    
    if ($changed) {
        Set-Content -Path $_.FullName -Value $content -Encoding UTF8
    }
}
