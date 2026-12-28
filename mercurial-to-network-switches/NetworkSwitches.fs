// Sends requests to the network switches
// https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/
// https://learn.srlinux.dev/blog/2024/vlans-on-sr-linux/
// https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/use-dom
module NetworkSwitches

open System
open System.IO
open System.Net.Http
open System.Net.Http.Headers
open System.Text
open System.Text.Json
open System.Text.Json.Nodes
open Mercurial

// Logs in to the network switches with the password
// https://learn.microsoft.com/en-us/dotnet/fundamentals/networking/http/httpclient-guidelines
// https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#authentication
// https://docs.docker.com/compose/how-tos/use-secrets/
let private httpClient =
    let password = File.ReadAllText("/run/secrets/network-switch-password").Trim()
    let loginBytes = Encoding.UTF8.GetBytes($"admin:{password}")
    // Gives up after 15 seconds
    let httpClient = new HttpClient(Timeout = TimeSpan.FromSeconds(15.0))

    httpClient.DefaultRequestHeaders.Authorization <-
        AuthenticationHeaderValue("Basic", Convert.ToBase64String(loginBytes))

    httpClient

// Sends one JSON-RPC request to a network switch
// https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#requestresponse-structure
let private callNetworkSwitch (networkSwitchName: string) (methodName: string) (parameters: obj) : JsonNode =
    let requestBody = JsonObject()
    requestBody["jsonrpc"] <- "2.0"
    requestBody["id"] <- 0
    requestBody["method"] <- methodName
    requestBody["params"] <- JsonSerializer.SerializeToNode(parameters)

    use request =
        new HttpRequestMessage(HttpMethod.Post, $"http://{networkSwitchName}/jsonrpc")

    request.Content <- new StringContent(requestBody.ToJsonString(), Encoding.UTF8, "application/json")
    use response = httpClient.Send(request)

    let reply =
        JsonNode.Parse(response.EnsureSuccessStatusCode().Content.ReadAsStream())

    // https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#error-handling
    if not (isNull (reply["error"])) then
        failwith (string (reply["error"]["message"]))

    reply["result"]

// Builds the command for an access port without VLAN tags
// I chose replace because it also removes what is not in the settings anymore
// https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#replace
// https://learn.srlinux.dev/blog/2024/vlans-on-sr-linux/#vlan-tagging-disabled
let private buildPortCommand (port: PortSettings) : obj =
    let subinterface = JsonObject()
    subinterface["index"] <- 0
    subinterface["type"] <- "bridged"
    subinterface["admin-state"] <- "enable"

    let settings = JsonObject()
    settings["admin-state"] <- (if port.Enabled then "enable" else "disable")
    settings["subinterface"] <- JsonArray(subinterface)

    // SR Linux does not accept an empty description
    if port.Label <> "" then
        settings["description"] <- port.Label

    {|
        action = "replace"
        path = $"/interface[name={port.Name}]"
        value = settings
    |}

// Builds the command for one VLAN and its ports
// To my understanding SR Linux just calls a VLAN a mac-vrf network instance basically
// https://learn.srlinux.dev/blog/2024/vlans-on-sr-linux/#mac-vrf
let private buildVlanCommand (ports: PortSettings list) (vlan: int) : obj =
    let portsInVlan =
        ports
        |> List.filter (fun port -> port.Vlan = vlan)
        |> List.map (fun port -> {| name = $"{port.Name}.0" |})

    let settings = JsonObject()
    settings["type"] <- "mac-vrf"
    settings["admin-state"] <- "enable"
    settings["interface"] <- JsonSerializer.SerializeToNode(portsInVlan)

    {|
        action = "replace"
        path = $"/network-instance[name=vlan-{vlan}]"
        value = settings
    |}


// Applies all the settings of one network switch or none of them
// https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#set
// https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#multiple-actions
let applySettings (networkSwitch: NetworkSwitchSettings) : string =
    let portCommands = networkSwitch.Ports |> List.map buildPortCommand

    let vlanCommands =
        networkSwitch.Vlans |> List.map (buildVlanCommand networkSwitch.Ports)

    try
        callNetworkSwitch
            networkSwitch.Name
            "set"
            {|
                commands = portCommands @ vlanCommands
            |}
        |> ignore

        "Applied to the network switch"
    with error ->
        $"Not applied to the network switch\n{error.Message}"
