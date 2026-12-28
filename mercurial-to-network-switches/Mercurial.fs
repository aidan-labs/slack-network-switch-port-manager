// Reads from the Mercurial repository
// https://www.mercurial-scm.org/doc/hg.1.html
// https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/how-to
module Mercurial

open System.Diagnostics
open System.Text.Json

// The settings of one port in the file of its network switch
// https://learn.microsoft.com/en-us/dotnet/fsharp/language-reference/records
type PortSettings =
    {
        Name: string
        Vlan: int
        Label: string
        Enabled: bool
    }

// The file of one network switch in the Mercurial repository
type NetworkSwitchSettings =
    {
        Name: string
        Vlans: int list
        Ports: PortSettings list
    }

// Runs one Mercurial command in the repository and returns what it printed
// https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.processstartinfo.-ctor?view=net-10.0
let private runHg (arguments: string list) : string =
    let startInfo = ProcessStartInfo("hg", arguments)
    // The folder of the Mercurial repository
    startInfo.WorkingDirectory <- "/mercurial-repository"
    startInfo.RedirectStandardOutput <- true
    startInfo.RedirectStandardError <- true
    use hgProcess = Process.Start(startInfo)
    let output = hgProcess.StandardOutput.ReadToEnd()
    let error = hgProcess.StandardError.ReadToEnd()
    hgProcess.WaitForExit()

    if hgProcess.ExitCode <> 0 then
        failwith error

    output

let private readLines (text: string) : string list = List.ofArray (text.Trim().Split('\n'))

// Reads the name of every file in the newest commit
let readFileNames () : string list =
    runHg [ "files"; "--rev"; "tip" ] |> readLines

// Reads the names of the files that one commit changed
let readChangedFileNames (commitId: string) : string list =
    runHg [ "status"; "--change"; commitId; "--no-status" ] |> readLines

// Reads the settings of one network switch
let readNetworkSwitchSettings (commitId: string) (fileName: string) : NetworkSwitchSettings =
    let json = runHg [ "cat"; "--rev"; commitId; fileName ]
    JsonSerializer.Deserialize<NetworkSwitchSettings>(json, JsonSerializerOptions.Web)
