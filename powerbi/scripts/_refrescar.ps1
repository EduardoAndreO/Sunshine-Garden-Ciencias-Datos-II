param([int]$Port = 52880)
Add-Type -Path "C:\Program Files\WindowsApps\Microsoft.MicrosoftPowerBIDesktop_2.160.1233.0_x64__8wekyb3d8bbwe\bin\Microsoft.PowerBI.AdomdClient.dll" -ErrorAction SilentlyContinue
$cn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Port")
$cn.Open()
$cmd = $cn.CreateCommand(); $cmd.CommandText = 'EVALUATE SELECTCOLUMNS(INFO.CATALOGS(), "db", [CATALOG_NAME])'
try { $r = $cmd.ExecuteReader(); $r.Read() | Out-Null; $db = $r.GetValue(0); $r.Close() } catch { $db = $cn.Database }
"DB: $db"
$cmd2 = $cn.CreateCommand()
$cmd2.CommandText = '{"refresh":{"type":"full","objects":[{"database":"' + $db + '"}]}}'
try { $cmd2.ExecuteNonQuery() | Out-Null; "REFRESH OK" } catch { "REFRESH ERROR: " + $_.Exception.Message }
$cn.Close()
