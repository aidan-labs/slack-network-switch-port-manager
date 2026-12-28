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

// Describes the 20 newest commits about one port
let describePortHistory (networkSwitchName: string) (portName: string) : string =
    let topic = $"{networkSwitchName} {portName}: "

    // https://www.mercurial-scm.org/help/topics/templating#keywords
    // https://docs.slack.dev/messaging/formatting-message-text/#linking-urls
    let link = "<http://localhost:8000/rev/{node|short}|{node|short}>"
    // https://www.rfc-editor.org/rfc/rfc3339#section-5.6
    let time = "{date(date, '%Y-%m-%d %H:%M')} UTC"
    // Leaves out the Slack ID
    let userName = "{sub(' [^ ]*$', '', user)|escape}"
    let template = $"{link}\n{time} by {userName}\n" + "{desc|escape}\n\n"

    // https://www.mercurial-scm.org/doc/hg.1.html#revsets
    let revisions = $"reverse(desc('{topic}'))"

    match runHg [ "log"; "--rev"; revisions; "--limit"; "20"; "--template"; template ] with
    | "" -> "No changes yet"
    | history ->
        // https://docs.slack.dev/messaging/formatting-message-text/#escaping
        history.Trim().Replace(topic, "").Replace("&quot;", "\"").Replace("&#39;", "'")
