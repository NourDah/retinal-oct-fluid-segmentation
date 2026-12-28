# Export a built .docx to PDF through Word.
#
# JMI requires a merged PDF at initial submission: "At initial submission, we
# require a combined PDF that contains the manuscript file and all figures."
# The .docx that docs/make_paper_docx.py produces already carries the figures
# and tables in-line, so a straight export is the merged file the journal asks
# for -- there is nothing to splice together afterwards.
#
# Fields are updated before the export. The manuscript has no table of
# contents, but the footer's page number is a field, and Word has been known
# to leave fields unrendered in an automated export, which is how a thesis
# shipped once with an empty contents page.
#
#   powershell -NoProfile -File scripts/export_pdf.ps1 -In "<in.docx>" -Out "<out.pdf>"

param(
    [Parameter(Mandatory = $true)][string]$In,
    [Parameter(Mandatory = $true)][string]$Out
)

$ErrorActionPreference = "Stop"

$inPath  = (Resolve-Path -LiteralPath $In).Path
$outPath = [System.IO.Path]::GetFullPath(
    [System.IO.Path]::Combine((Get-Location).Path, $Out))

if (Test-Path -LiteralPath $outPath) { Remove-Item -LiteralPath $outPath -Force }

$word = $null
$doc  = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0

    # ReadOnly, and no automatic format conversion prompts.
    $doc = $word.Documents.Open($inPath, $false, $true)

    # Render every field, in the body and in each header and footer.
    $doc.Fields.Update() | Out-Null
    foreach ($section in $doc.Sections) {
        foreach ($header in $section.Headers) { $header.Range.Fields.Update() | Out-Null }
        foreach ($footer in $section.Footers) { $footer.Range.Fields.Update() | Out-Null }
    }

    # 17 = wdExportFormatPDF, 0 = wdExportOptimizeForPrint.
    $doc.ExportAsFixedFormat($outPath, 17, $false, 0)

    $pages = $doc.ComputeStatistics(2)   # 2 = wdStatisticPages
    $words = $doc.ComputeStatistics(0)   # 0 = wdStatisticWords
    Write-Output "  exported : $outPath"
    Write-Output "  pages    : $pages"
    Write-Output "  words    : $words"
}
finally {
    if ($null -ne $doc)  { $doc.Close($false)  | Out-Null }
    if ($null -ne $word) { $word.Quit()        | Out-Null }
    if ($null -ne $word) {
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
    }
}

if (-not (Test-Path -LiteralPath $outPath)) {
    throw "Word reported no error but produced no file at $outPath"
}
$size = (Get-Item -LiteralPath $outPath).Length
Write-Output "  bytes    : $size"
if ($size -lt 50000) {
    throw "PDF is implausibly small ($size bytes) for a manuscript with figures"
}
