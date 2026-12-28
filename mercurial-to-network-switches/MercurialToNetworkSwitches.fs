// Connects Mercurial to the network switches
module MercurialToNetworkSwitches

open Mercurial
open NetworkSwitches

// https://learn.microsoft.com/en-us/dotnet/fsharp/language-reference/functions/entry-point
[<EntryPoint>]
let main _ =
    // The network switches could have missed commits while this was not running
    for fileName in readFileNames () do
        let response = applySettings (readNetworkSwitchSettings "tip" fileName)
        printfn $"{fileName}: {response}"

    0
