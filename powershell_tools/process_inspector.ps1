# powershell_tools/process_inspector.ps1
#
# Description:
#   A PowerShell script for detailed process inspection. It queries the Win32_Process
#   class to gather forensically relevant information about all running processes
#   and formats it into a structured report.

# --- Script Parameters ---
[CmdletBinding()]
param (
    # If a Process ID is provided, the script will only inspect that specific process.
    [Parameter(Mandatory=$false)]
    [int]$ProcessId
)

# --- Main Logic ---
try {
    # Define the properties we want to extract.
    $properties = @(
        "ProcessId",
        "ParentProcessId",
        "Name",
        "ExecutablePath",
        "CommandLine",
        "CreationDate"
    )

    # Build the filter for the WMI query.
    $filter = ""
    if ($PSBoundParameters.ContainsKey('ProcessId')) {
        $filter = "ProcessId = $ProcessId"
    }

    # Query for the process information using Get-CimInstance for modern PowerShell.
    $processes = Get-CimInstance -ClassName Win32_Process -Property $properties -Filter $filter

    if (-not $processes) {
        if ($PSBoundParameters.ContainsKey('ProcessId')) {
            Write-Output "[POWERSHELL INFO] No process found with ID: $ProcessId"
        } else {
            Write-Output "[POWERSHELL INFO] No processes found."
        }
        exit 0
    }

    # --- Format Output ---
    $output = ""
    foreach ($process in $processes) {
        $output += "================================================================================`n"
        $output += "  Process Name:    $($process.Name)`n"
        $output += "  Process ID:      $($process.ProcessId)`n"
        $output += "  Parent PID:      $($process.ParentProcessId)`n"
        $output += "  Creation Date:   $($process.CreationDate)`n"
        $output += "  Executable Path: $($process.ExecutablePath)`n"
        $output += "  Command Line:    $($process.CommandLine)`n"
        $output += "================================================================================`n`n"
    }

    # Write the final formatted string to the output stream.
    Write-Output $output.Trim()

} catch {
    # Catch any terminating errors and format them for the tool window.
    $errorMessage = "[POWERSHELL ERROR] An unexpected error occurred.`n"
    $errorMessage += "  - Error: $($_.Exception.Message)`n"
    $errorMessage += "  - Line: $($_.InvocationInfo.ScriptLineNumber)`n"
    Write-Output $errorMessage
    exit 1
}
