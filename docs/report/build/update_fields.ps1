# Opens Project_Report.docx in Microsoft Word, updates the page-number fields of the
# contents and list of figures, saves it, and exports Project_Report.pdf next to it.
# Usage (from docs/report/build): powershell -File update_fields.ps1
$ErrorActionPreference = "Stop"
$report = Resolve-Path (Join-Path $PSScriptRoot "..")
$docx = Join-Path $report "Project_Report.docx"
$pdf = Join-Path $report "Project_Report.pdf"

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($docx.ToString())
    $doc.Repaginate()
    foreach ($story in $doc.StoryRanges) { [void]$story.Fields.Update() }
    $doc.Repaginate()
    foreach ($story in $doc.StoryRanges) { [void]$story.Fields.Update() }
    $doc.Save()
    $doc.ExportAsFixedFormat($pdf.ToString(), 17)  # 17 = wdExportFormatPDF
    "Pages: " + $doc.ComputeStatistics(2)          # 2 = wdStatisticPages
    $doc.Close([ref]0)
}
finally {
    $word.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word)
}
"Updated $docx and wrote $pdf"
