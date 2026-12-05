# Prepare the private HTS SDK

## Identify the installation

Obtain the authorized SDK and test-environment guide through the broker’s private delivery channel. Use an operator-only directory. For the October 2022 package reviewed here, the release notes identify trader API **5.1.45.16** and market-data API **5.1.7.0**. Check the notes and shipped headers again when changing versions.

Set `HTS_SDK_ROOT` in your shell to the extracted directory containing `DFITC_SEC_API` and `Linux_x64_DEMO`. This variable is used by the commands on this page. The SDK takes its connection and login settings through its own interfaces.

| Local input | Purpose |
| --- | --- |
| `DFITC_SEC_API` | Platform-specific headers, libraries and collection plug-ins for Linux x64 and Windows x86/x64. |
| `Linux_x64_DEMO` | Vendor C++ sample, makefile, headers and linker libraries. |
| `win_x64_DEMO` / `win_x86_DEMO` | Matching Windows sample runtime, configuration examples and supporting files. |
| Broker access guide, API reference, FAQ and operating manual | Test front assignments, request fields, deployment modes and operator procedures for the supplied release. |

## Map the private configuration

The broker supplies the values below for the intended environment. Angle-bracketed entries describe where a private value belongs. Keep actual values in the operator’s restricted configuration or secret store.

| Setting | Local placeholder | Where it is used |
| --- | --- | --- |
| Options trading front | `tcp://<trading-host>:<port>` | Trading API initialization. |
| Market-data front | `tcp://<market-data-host>:<port>` | Market-data API initialization. |
| `accountID` and `password` | `<test-account>` and `<test-password>` | Options login. Confirm which credentials the market-data front expects separately. |
| `appID` and `authenticCode` | `<registered-app-id>` and `<broker-app-code>` | Broker application registration and authorization for options trading. Confirm the AppCode for the HTS account even when a client identifier is shared across systems. |
| `collectInterType` | `<broker-specified-collector>` | Select the collection interface and matching test plug-in from the private distribution when terminal collection is enabled. |
| `exchangeID` | `<assigned-exchange>` | Needed for the applicable secondary-node login in a dual-location account. |

The Windows sample groups the front addresses under `[配置信息]`, options accounts under `[SOP]`, and application registration under `[穿透白名单]` in `testapidemo.ini`. Its populated rows are examples. For unified access, the trading library reads the business-specific `ConnWithUA` switch from `DFITCSECTraderApi.ini` in the program’s working directory. Use the broker’s selected mode, communication credentials and certificate settings. Relay collection also requires the terminal information before login. Keep certificates, keys and both populated INI files private.

## Build and inspect the Linux sample offline

Use x86-64 Linux with GNU Make, G++, and GNU binutils. The sample makefile links against its own `lib` directory. This command creates a fresh output directory so the bundled object and executable cannot satisfy the build. The temporary output is removed at the end of the subshell.

```bash
(
  set -eu
  sample="${HTS_SDK_ROOT:?Set HTS_SDK_ROOT to the private SDK directory}/Linux_x64_DEMO"
  test -r "$sample/src/ApiDemo.cpp"
  output=$(mktemp -d)
  trap 'rm -rf -- "$output"' EXIT
  make -C "$sample" A5_OUTDIR="$output" \
    CXXFLAGS='-std=c++11 -O2 -fPIC -fpermissive -MMD -MP -c' all
  readelf -h "$output/DFITC_SEC_Demo"
  readelf -d "$output/DFITC_SEC_Demo"
)
```

On GCC 15 the vendor input routine compares a pointer with a character literal. The sample-specific `-fpermissive` flag allows compilation with warnings. A successful link and an ELF64 x86-64 header verify the offline build. Dynamic entries show the linked interfaces. Authentication, collector loading at runtime and market-data reception require separate broker acceptance testing.

## How a private integration uses the SDK

The trading and market-data APIs have independent instances and callbacks. Initialize each with its assigned front and callback object. Use a dedicated instance for each business type. On the options trading path, configure private-stream resumption before login if the application needs order and execution reports. On the market-data path, wait for the login response before subscribing with the exchange-prefixed contract identifier.

Requests complete asynchronously. Correlate the response with the request ID. The request return value reports local submission, the order callback reports exchange acknowledgement, and individual execution callbacks report fills. Keep callbacks short. Keep session logs and private-stream state in operator-owned storage, associated with the correct account and session.

## Troubleshooting

| Observation | Check |
| --- | --- |
| A linker library is missing | Use the matching Linux sample `include` and `lib` directories. The standalone API layout also contains versioned libraries and a compressed market-data library. |
| Wrong architecture or missing headers | Check the selected SDK platform and inspect files with `readelf`. On Windows, match the library set to the application’s bitness. |
| A login or subscription setting is unclear | Compare the field with the shipped header and private guide. Verify the assigned environment, collector edition and authorization through the approved operator process. |
| Rebuilding after an SDK update | Use a new private extraction and a fresh build directory. Keep the previously verified private installation available for rollback. |

[Return to the project guide](../README.md)
