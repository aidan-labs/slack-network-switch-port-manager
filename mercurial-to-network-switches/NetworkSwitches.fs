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

    // Learns the IP address of each device from the ARP messages it sends
    // https://documentation.nokia.com/srlinux/24-10/books/vpn-services/evpn-vxlan-tunnels-layer-2.html
    let proxyArp = JsonObject()
    proxyArp["admin-state"] <- "enable"
    proxyArp["dynamic-learning"] <- JsonObject()
    proxyArp["dynamic-learning"]["admin-state"] <- "enable"

    let settings = JsonObject()
    settings["type"] <- "mac-vrf"
    settings["admin-state"] <- "enable"
    settings["interface"] <- JsonSerializer.SerializeToNode(portsInVlan)
    settings["bridge-table"] <- JsonObject()
    settings["bridge-table"]["proxy-arp"] <- proxyArp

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

// Reads the state at one path
// https://learn.srlinux.dev/tutorials/programmability/json-rpc/basics/#get
let private readState (networkSwitchName: string) (path: string) : JsonNode =
    let parameters =
        {|
            commands = [ {| path = path |} ]
            datastore = "state"
        |}

    (callNetworkSwitch networkSwitchName "get" parameters)[0]

let private readPortNamesInVlan (networkSwitchName: string) (vlan: int) : string list =
    let state = readState networkSwitchName $"/network-instance[name=vlan-{vlan}]"

    match state["interface"] with
    | null -> []
    | interfaces -> [ for item in interfaces.AsArray() -> string(item["name"]).Replace(".0", "") ]

// Describes which ports are in each VLAN
let describeVlans (networkSwitch: NetworkSwitchSettings) : string =
    networkSwitch.Vlans
    |> List.map (fun vlan ->
        match readPortNamesInVlan networkSwitch.Name vlan with
        | [] -> $"VLAN {vlan}\nno ports"
        | portNames -> $"VLAN {vlan}\n" + String.concat "\n" portNames)
    |> String.concat "\n\n"

// Describes the state of one port
// To my understanding Admin state is what the port is set to and Oper state is if it is really working
// Also basically if anything else is actually connected to it or it is idle
// https://www.rfc-editor.org/rfc/rfc2863
// The names are from the existing model of an interface
// https://github.com/nokia/srlinux-yang-models/blob/v24.10.7/srlinux-yang-models/srl_nokia/models/interfaces/srl_nokia-interfaces.yang
let describePortStatus (networkSwitch: NetworkSwitchSettings) (portName: string) : string =
    let port = readState networkSwitch.Name $"/interface[name={portName}]"
    let adminState = string (port["admin-state"])
    let operState = string (port["oper-state"])
    let label = string (port["description"])

    let vlans =
        networkSwitch.Vlans
        |> List.filter (fun vlan -> List.contains portName (readPortNamesInVlan networkSwitch.Name vlan))
        |> List.map string
        |> String.concat ", "

    [
        $"Port: {portName}"
        $"Admin state: {adminState}"
        $"Oper state: {operState}"
        "VLAN: " + (if vlans = "" then "none" else vlans)
        "Label: " + (if label = "" then "none" else label)
    ]
    |> String.concat "\n"

let private readTable (networkSwitchName: string) (path: string) (listName: string) : JsonNode list =
    match (readState networkSwitchName path)[listName] with
    | null -> []
    | rows -> List.ofSeq (rows.AsArray())

// Finds a device in one VLAN of one network switch
// The MAC table has the port that each MAC address was last seen on
// https://learn.srlinux.dev/cli/show-commands/network-instance/
// Another tool for SR Linux reads the same table
// https://github.com/srl-labs/nornir-srl/blob/main/nornir_srl/connections/layer2.py
// The proxy-ARP table has the MAC address of each IP address
// https://github.com/nokia/srlinux-yang-models/blob/v24.10.7/srlinux-yang-models/srl_nokia/models/network-instance/srl_nokia-bridge-table-proxy-arp-nd.yang
let private findDeviceInVlan (networkSwitchName: string) (address: string) (vlan: int) : string list =
    let path = $"/network-instance[name=vlan-{vlan}]/bridge-table"

    let ipRows =
        readTable networkSwitchName $"{path}/proxy-arp/table-entries" "neighbor"

    [
        for row in readTable networkSwitchName $"{path}/mac-table" "mac" do
            let macAddress = string (row["address"])
            let portName = string(row["destination"]).Replace(".0", "")

            let ipAddresses =
                ipRows
                |> List.filter (fun ipRow -> string (ipRow["link-layer-address"]) = macAddress)
                |> List.map (fun ipRow -> string (ipRow["ipv4-address"]))

            let ipText =
                if ipAddresses.IsEmpty then
                    "none"
                else
                    String.concat ", " ipAddresses

            if macAddress = address || List.contains address ipAddresses then
                $"Switch: {networkSwitchName}\nPort: {portName}\nVLAN: {vlan}\nMAC: {macAddress}\nIP: {ipText}"
    ]

// Describes where a device is
let describeDevice (networkSwitches: NetworkSwitchSettings list) (address: string) : string =
    // SR Linux writes MAC addresses in capital letters with colons
    let address = address.Trim().ToUpper().Replace("-", ":")

    let devices =
        [
            for networkSwitch in networkSwitches do
                for vlan in networkSwitch.Vlans do
                    yield! findDeviceInVlan networkSwitch.Name address vlan
        ]

    match devices with
    | [] -> $"No device found with {address}"
    | _ -> String.concat "\n\n" devices
