param(
    [string]$ReportPath = (Join-Path $PSScriptRoot "..\PhonePay.pbix")
)

$ErrorActionPreference = "Stop"
$reportPath = [System.IO.Path]::GetFullPath($ReportPath)
$desktopProcesses = @(
    Get-CimInstance Win32_Process -Filter "Name='PBIDesktop.exe'" |
        Where-Object {
            $_.CommandLine -and
            $_.CommandLine.IndexOf(
                $reportPath,
                [System.StringComparison]::OrdinalIgnoreCase
            ) -ge 0
        }
)

if ($desktopProcesses.Count -ne 1) {
    throw "Open exactly one Power BI Desktop window for '$reportPath' before exporting."
}

$desktopProcess = $desktopProcesses[0]
$modelProcesses = @(
    Get-CimInstance Win32_Process -Filter "Name='msmdsrv.exe'" |
        Where-Object { $_.ParentProcessId -eq $desktopProcess.ProcessId }
)
if ($modelProcesses.Count -ne 1) {
    throw "Could not identify the Power BI model process for '$reportPath'."
}

if ($modelProcesses[0].CommandLine -notmatch '-s\s+"([^"]+)"') {
    throw "Could not find the Power BI model data directory."
}
$modelDataPath = $Matches[1]
$portPath = Join-Path $modelDataPath "msmdsrv.port.txt"
if (-not (Test-Path $portPath)) {
    throw "Power BI model port file was not found. Wait for the report to finish loading."
}
$port = [System.IO.File]::ReadAllText(
    $portPath,
    [System.Text.Encoding]::Unicode
).Trim()
if ($port -notmatch '^\d+$') {
    throw "Power BI model port file contains an invalid port."
}

$powerBiBin = Split-Path $desktopProcess.ExecutablePath
$adomdPath = Join-Path $powerBiBin "Microsoft.PowerBI.AdomdClient.dll"
if (-not (Test-Path $adomdPath)) {
    throw "Power BI ADOMD client was not found at '$adomdPath'."
}

$resolver = [System.ResolveEventHandler]{
    param($sender, $eventArgs)
    $assemblyName = (New-Object System.Reflection.AssemblyName($eventArgs.Name)).Name + ".dll"
    $candidate = Join-Path $powerBiBin $assemblyName
    if (Test-Path $candidate) {
        return [System.Reflection.Assembly]::LoadFrom($candidate)
    }
    return $null
}
[AppDomain]::CurrentDomain.add_AssemblyResolve($resolver)
$adomd = [System.Reflection.Assembly]::LoadFrom($adomdPath)
$connectionType = $adomd.GetType(
    "Microsoft.AnalysisServices.AdomdClient.AdomdConnection",
    $true
)
$connectionConstructor = $connectionType.GetConstructor([type[]]@([string]))
$connection = $connectionConstructor.Invoke(
    [object[]]@("Data Source=localhost:$port")
)
$openMethod = $connectionType.GetMethods() |
    Where-Object { $_.Name -eq "Open" -and $_.GetParameters().Length -eq 0 } |
    Select-Object -First 1
$closeMethod = $connectionType.GetMethods() |
    Where-Object { $_.Name -eq "Close" -and $_.GetParameters().Length -eq 0 } |
    Select-Object -First 1
$openMethod.Invoke($connection, [object[]]@())

$tables = @(
    "aggreated_transaction",
    "aggreated_user",
    "aggreated_insurance",
    "map_transaction",
    "map_user"
)
$outputDirectory = Join-Path $PSScriptRoot "..\data\powerbi"
New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
$command = $connectionType.GetMethod("CreateCommand", [type[]]@()).Invoke(
    $connection,
    [object[]]@()
)
$commandType = $command.GetType()
$commandText = $commandType.GetProperty("CommandText")
$executeReader = $commandType.GetMethod("ExecuteReader", [type[]]@())
$encoding = New-Object System.Text.UTF8Encoding($false)

function ConvertTo-CsvField {
    param([object]$Value)

    if ($null -eq $Value -or $Value -is [DBNull]) {
        return '""'
    }
    if ($Value -is [datetime]) {
        $text = $Value.ToString("o", [Globalization.CultureInfo]::InvariantCulture)
    }
    else {
        $text = [System.Convert]::ToString(
            $Value,
            [Globalization.CultureInfo]::InvariantCulture
        )
    }
    return '"' + $text.Replace('"', '""') + '"'
}

try {
    foreach ($table in $tables) {
        $commandText.SetValue($command, "EVALUATE '$table'")
        $reader = $executeReader.Invoke($command, [object[]]@())
        $writer = $null
        $rowCount = 0
        $targetPath = Join-Path $outputDirectory "$table.csv"
        try {
            $writer = New-Object System.IO.StreamWriter($targetPath, $false, $encoding)
            $headers = for ($index = 0; $index -lt $reader.FieldCount; $index++) {
                $columnName = $reader.GetName($index)
                if ($columnName -match '\[(.+)\]$') {
                    $Matches[1]
                }
                else {
                    $columnName
                }
            }
            $writer.WriteLine((($headers | ForEach-Object { ConvertTo-CsvField $_ }) -join ","))
            while ($reader.Read()) {
                $values = for ($index = 0; $index -lt $reader.FieldCount; $index++) {
                    ConvertTo-CsvField $reader.GetValue($index)
                }
                $writer.WriteLine(($values -join ","))
                $rowCount++
            }
        }
        finally {
            if ($writer) {
                $writer.Dispose()
            }
            $reader.Close()
        }
        Write-Output "Exported $rowCount rows from $table to $targetPath"
    }
}
finally {
    $closeMethod.Invoke($connection, [object[]]@())
}
