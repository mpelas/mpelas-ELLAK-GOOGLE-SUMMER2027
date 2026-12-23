$lastFolder = $null

Get-ChildItem -Path . -Filter *.md -File -Recurse | 
    Sort-Object DirectoryName, Name |
    ForEach-Object {
         if ($_.DirectoryName -ne $lastFolder) {
                    Write-Host "'nFolder: $($_.DirectoryName)"
                    $lastFolder = $_.DirectoryName
		}
		$output = [system.IO.Path]::ChangeExtension($_.FullName,'.odt')
		& pandoc $_.FullName -o $output --quiet

		Write-Host $_.Name
	}	