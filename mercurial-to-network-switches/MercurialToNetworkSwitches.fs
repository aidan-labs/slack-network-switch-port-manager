// Connects Mercurial to the network switches
module MercurialToNetworkSwitches

open System.Net
open System.Text

open Mercurial
open NetworkSwitches

// Escapes the three characters that Slack reads as formatting
// https://docs.slack.dev/messaging/formatting-message-text/#escaping
let private escapeText (text: string) : string =
    text.Replace("&", "&amp;").Replace("<", "&lt;").Replace(">", "&gt;")

// Applies the files that one commit changed
let private applyCommit (commitId: string) : string =
    readChangedFileNames commitId
    |> List.map (fun fileName -> applySettings (readNetworkSwitchSettings commitId fileName))
    |> String.concat "\n"

let private respondToRequest (request: HttpListenerRequest) : string =
    let networkSwitchName = request.QueryString["network-switch"]
    let portName = request.QueryString["port"]

    let readNewestSettings () =
        readNetworkSwitchSettings "tip" $"{networkSwitchName}.json"

    try
        match request.Url.AbsolutePath with
        | "/apply-commit" -> applyCommit request.QueryString["commit"]
        | "/port-status" -> escapeText (describePortStatus (readNewestSettings ()) portName)
        | "/vlans" -> describeVlans (readNewestSettings ())
        | "/port-history" -> describePortHistory networkSwitchName portName
        | "/find-device" ->
            let networkSwitches = readFileNames () |> List.map (readNetworkSwitchSettings "tip")

            escapeText (describeDevice networkSwitches request.QueryString["address"])
        | path -> $"There is nothing at {path}"
    with error ->
        error.Message

// https://learn.microsoft.com/en-us/dotnet/fsharp/language-reference/functions/entry-point
[<EntryPoint>]
let main _ =
    // The network switches could have missed commits while this was not running
    for fileName in readFileNames () do
        let response = applySettings (readNetworkSwitchSettings "tip" fileName)
        printfn $"{fileName}: {response}"

    // https://learn.microsoft.com/en-us/dotnet/api/system.net.httplistener?view=net-10.0
    use listener = new HttpListener()
    listener.Prefixes.Add("http://*:8080/")
    listener.Start()

    // Answers one request at a time
    while true do
        let context = listener.GetContext()
        let response = respondToRequest context.Request
        context.Response.Close(Encoding.UTF8.GetBytes(response), false)

    0
