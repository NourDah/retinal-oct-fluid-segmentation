# Update the generated thesis's Word fields and report what it became.
#
# The build writes the contents, list of tables and list of figures as Word
# field codes, which carry no entries until Word evaluates them. Opening the
# file in Word and pressing the keys does it; so does this, without opening
# a window. Run it after every build, or the three lists ship empty.
#
#   powershell -ExecutionPolicy Bypass -File docs\update_thesis_fields.ps1

$ErrorActionPreference = 'Stop'
$path = Join-Path $env:USERPROFILE 'Desktop\M2 thesis\OCT Thesis - full draft.docx'

if (-not (Test-Path $path)) { throw "not found: $path" }

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($path, $false, $false)
    try {
        # Twice: the lists change the pagination that the lists report.
        foreach ($pass in 1, 2) {
            $doc.Fields.Update() | Out-Null
            foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
            foreach ($tof in $doc.TablesOfFigures) { $tof.Update() }
            $doc.Repaginate()
        }

        # wdNumberOfPagesInDocument = 4, wdStatisticWords = 0
        $pages = $doc.ComputeStatistics(2)
        $words = $doc.ComputeStatistics(0)
        $entries = 0
        foreach ($toc in $doc.TablesOfContents) {
            $entries += ($toc.Range.Paragraphs.Count)
        }

        $doc.Save()
        "pages:          $pages"
        "words:          $words"
        "tables:         $($doc.Tables.Count)"
        "inline shapes:  $($doc.InlineShapes.Count)"
        "contents lines: $entries"
    }
    finally { $doc.Close($true) }
}
finally { $word.Quit() }
