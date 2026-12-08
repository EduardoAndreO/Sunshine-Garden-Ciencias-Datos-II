param([int]$Port = 52880)
Add-Type -Path "C:\Program Files\WindowsApps\Microsoft.MicrosoftPowerBIDesktop_2.160.1233.0_x64__8wekyb3d8bbwe\bin\Microsoft.PowerBI.AdomdClient.dll"
$cn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Port")
$cn.Open()
function Q($dax) {
  $cmd = $cn.CreateCommand(); $cmd.CommandText = $dax
  try { $r = $cmd.ExecuteReader()
    while ($r.Read()) { $row = @(); for ($i=0; $i -lt $r.FieldCount; $i++) { $row += "$($r.GetName($i))=$($r.GetValue($i))" }; $row -join " | " }
    $r.Close() } catch { "ERROR: " + $_.Exception.Message }
}
Q 'EVALUATE SELECTCOLUMNS(INFO.TABLES(), "t", [Name])' 
Q 'EVALUATE ROW("asist", COUNTROWS(fact_asistencia), "alumnos", [Alumnos], "aus", [% Ausencia], "cron", [% Meses crónicos], "rojo", [Alumnos en rojo], "amar", [Alumnos en amarillo], "acierto", [Acierto de la alerta], "recall", [Recall modelo], "regla", [Recall regla actual], "prauc", [PR-AUC modelo], "rocauc", [ROC-AUC modelo], "riesgo", [Riesgo medio pronosticado])'
Q 'EVALUATE SUMMARIZECOLUMNS(dim_fecha[anio], "aus", [% Ausencia], "n", COUNTROWS(fact_asistencia))'
Q 'EVALUATE SUMMARIZECOLUMNS(dim_centro[nombre], "riesgo_oct", [Riesgo medio (oct)], "n_oct", [Alumnos evaluados (oct)])'
$cn.Close()
