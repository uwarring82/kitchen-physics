# What can the TM7 exchange locally?

**LAN and Bluetooth tests, 27 December 2026.** A TM7 answered pings from a Mac. HTTP and HTTPS timed out. One BLE signal weakened by at least 20 dB when the Mac moved from 20 cm to 4 m away from the TM7. The identifier disappeared when the owner switched off Bluetooth on the TM7 and did not return within the observation window after reactivation. Attribution remains uncertain. See the [German field notes](tm7-lan-2026-12-27.md#abstandsversuch-bei-eingeschaltetem-bluetooth). The phone trials below and the first sensor measurements remain open.

**Evidence review, 26 December 2026.** The sources below document Bluetooth proximity and accessory links. None provides a reproducible way for a Mac to read the TM7's own sensors, transfer a custom program or change cooking parameters directly over the LAN or Bluetooth.

Here, *local* means that a **new** event can travel between devices with internet access removed from both ends. A local connection to a separate probe, including a MEATER+, says nothing about the path used by the appliance.

## What the sources establish

| Function | Documented path | Experimental implication |
| --- | --- | --- |
| [Recipe handover](https://globalsupport.vorwerk.com/hc/en-us/articles/21973848883868-How-Do-I-Use-the-Recipe-Transfer-Feature-to-send-recipes-from-my-Smartphone-to-my-Thermomix-TM7) | Bluetooth detects a nearby TM7. Internet connectivity carries the selected official Cookidoo recipe. | Score detection and recipe arrival separately. Created Recipes are excluded from this shortcut. |
| [Created Recipes](https://support-gb.vorwerk.com/hc/en-gb/articles/19200758508700-Can-recipes-be-created-rated-and-translated-directly-on-the-TM7) | Cookidoo synchronizes custom recipes to the appliance. | Account synchronization does not establish a local file import path. Keep protocols independently on the Mac. |
| [Offline operation](https://support-de.vorwerk.com/hc/de/articles/35633525326738-Sind-alle-Funktionen-und-Modi-des-Thermomix-TM7-auch-offline-verf%C3%BCgbar-Welche-Rezepte-kann-ich-offline-kochen) | Modes and previously saved recipes can work from device storage. | Opening a saved recipe is a cache control. |
| [Remote monitoring](https://globalsupport.vorwerk.com/hc/en-us/articles/21973787037724-How-Can-I-Use-Remote-Monitoring-to-Track-My-Thermomix-TM7-Cooking-from-My-Smartphone) | Vorwerk specifies internet connectivity, an active Cookidoo 3.0 subscription and activities lasting at least three minutes. The app can silence a completion signal. Cooking parameters are controlled on the appliance. | A short step can give a false negative. No guaranteed sampling interval or direct access to scale, motor speed or heater power is documented here. |
| [Thermomix Sensor](https://support-de.vorwerk.com/hc/de/articles/35088505624978-Wie-verbinde-ich-den-Thermomix-Sensor-mit-meinem-Thermomix-TM7-TM6) | This optional probe pairs over Bluetooth. [Rotisseur](https://github.com/jeje/rotisseur) reads the accessory via its charger. | This measures the separate probe, independently of the bowl sensor. |

The [thermomix-ha](https://github.com/surfingbytes/thermomix-ha) and [ioBroker.cookidoo](https://github.com/typhosj/ioBroker.cookidoo) projects describe Firebase Cloud Messaging for live status. A receiver running on the home network can still depend on the cloud. The former reports current and target temperature fields when available. Treat these as app-level status with possible delay and missing updates.

## A controlled test using the normal controls

Open [tm7.html](../tm7.html) locally on the Mac after downloading the project. This German worksheet records manual observations without network access. Select the planned condition and verify it independently. Click once at the source event and again at arrival. A negative result can be saved only after 60 seconds. A late observation is labelled `late`. Export JSON before closing the page. Unverified conditions are descriptive only.

The Mac is the observer. Use the iPhone's Cookidoo app and the TM7 controls for these trials. They test **product behaviour**. Even a successful offline transfer would leave Mac interoperability an open question.

1. Record the firmware, iOS and app versions, date, subscription eligibility and enabled features. Use the same account on both devices and keep the default account restriction. Keep a saved recipe on the TM7 as a control.
2. On a network you manage, use an isolated test Wi-Fi network if available. To remove internet while retaining Wi-Fi, disconnect only its upstream link. Disable mobile data and automatic fallback to other networks on the phone. Check that the TM7 and phone remain associated in LAN trials and that both have lost internet access. If that distinction cannot be verified, mark the condition uncertain.
3. For each row, set the condition **before** generating any test event. Use Settings for radio changes. For each “no”, check that both devices lack that connection. Record exceptions if a control is unavailable. Keep the phone nearby. Start with the online baseline and finish by restoring it. Repeat any unexpected positive result twice with fresh events.

| Run | Shared Wi-Fi | Internet on both | Bluetooth on both | Comparison |
| --- | --- | --- | --- | --- |
| A | yes | yes | yes | Confirm each feature first |
| B | yes | yes | no | Bluetooth dependence with internet available |
| C | yes | no | yes | Any offline exchange? |
| D | yes | no | no | Could Wi-Fi alone suffice? |
| E | no | no | yes | Could Bluetooth alone suffice? |
| F | no | no | no | Detect cached or predicted state |
| A2 | yes | yes | yes | Check recovery and delayed delivery |

**Recipe test.** Observe whether the app offers handover. Choose a different official recipe on the phone after setting the condition. Record whether the TM7 opens that specific recipe within 60 seconds. If the offline app cannot offer a selection, mark the test unavailable. Even a successful selection of cached content would demonstrate a message, without establishing how the full recipe arrived.

**Status test.** Use a normal supervised cooking activity that worked in A, with a step of at least five minutes. Start it at the TM7 under the test condition. Pause locally at a time chosen after the start, where supported. Record the displayed state on the TM7 and the phone at pause and 60 seconds later. A countdown can advance on the phone without any new data. Log updates arriving only after reconnection separately.

**Scoring.** Use `observed`, `absent within 60 s`, `unavailable` or `uncertain`. A reproducible fresh event in C, D or E with verified isolation, working A/A2 and no corresponding event in F supports local exchange for that feature. A failed online baseline leaves that feature untested. Negative results constrain only the tested feature, configuration and observation window. With no eligible subscription, restrict the trial to available controls and leave remote monitoring untested.

For a manual alternative, copy this header into a private CSV, one row per event. Use the Mac clock for both observations. The delay includes human reaction and display refresh. Omit account identifiers, network names and device addresses from public summaries.

```csv
run,repeat,firmware,ios,app,eligible,wifi,internet,bluetooth,condition_verified,event,source_utc,observed_utc,outcome,notes
```

Until a direct interface is demonstrated, record the displayed settings manually and log the external probe separately. Neither delayed app notifications nor a missing connection should be used to control heating.

## If there is no Cookidoo subscription

The [German Cookidoo FAQ](https://www.vorwerk.com/de/de/c/home/service/thermomix/haeufige-fragen/faq-cookidoo) lists manual cooking, the appliance modes and around 200 on-device recipes after initial internet setup. Plan on entering time, temperature and speed by hand. Keep each recipe with its revision and actual operator actions. Our [example](../protocols/chocolate-pilot.json) distinguishes sample targets from appliance settings. The proposed lower bath temperatures are outside the regular TM7 heating range.

The external probe, phone sensors and this worksheet work independently of Cookidoo. A later comparison with an eligible account should use the same test conditions. Store no passwords, app tokens or exported commercial recipe content here.

## Worksheet verification

With Python Playwright and its Chromium installed, run `python3 checks/worksheet.py`. Set `CHROMIUM_BIN` to an existing Chromium executable if needed. The test uses a simulated clock at two viewport widths with networking disabled. It checks the form and JSON export only.
