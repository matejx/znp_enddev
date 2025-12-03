## ZNP Zigbee End Device demo

This is a python implementation of a Zigbee End Device using TI ZNP on one of the many available CC2530 modules.
The scripts aim to be compatible with python (for development) and micropython (for production). The micropython
implementation is written for RPi pico. Using a different board will likely require some changes.

[![pico_e18](images/pico_e18_small.jpg)]

This work is based on information presented here:

https://www.hilltop-cottage.info/blogs/adam/using-z-stack-znp-to-make-diy-zigbee-devices-to-work-with-zigbee2mqtt/

If you're just starting out with ZNP you may want to read it first.

Also, the following documentation was essential:
* Zigbee Alliance, Cluster Library Specification, Document 07-5123 Revision 8 (pdf, 1213 pages)
* Texas Instruments, CC2530 ZNP Interface Specification (pdf, 138 pages)

### Prerequisites

The prerequisites for using this script are:
* CC2530 flashed with KoenKK's firmware
* firmware role configured as End Device (ZCD_NV_STARTUP_OPTION = 2)

The latter can be done by executing
```
./cfg.py 0x87 2
```
when connected to the device via serial port at /dev/ttyUSB0.

### Functionality

The script reports the following clusters:

1. Basic
2. Power cfg
3. Identify
4. Groups
5. Scenes
6. On/Off
7. Time
8. Illumination measurement
9. Temperature measurement

but only implements some of them and even those minimally (what was observed to be required by Home Assistant).

Adding new clusters should be easy:

1. add a new *cluster_name_dt* dict to zcl.py, defining the cluster's attributes' data types
2. add a new *ep1_cluster_name* dict to main.py, defining the cluster's default attribute values
3. add *ep1_cluster_name* to the list of clusters of the zbd EndDevice instantiation (main.py)
4. depending on your cluster, you might have to implement cluster local command handling in *cluster_local_cmd()*

Attribute reporting is implemented, currently simply at max_requested_interval/4.

### To reset or not to reset

The code can start in 2 ways:
1. by resetting the module (./main.py reset)
2. by not resetting the module (./main.py)

Since program arguments cannot be passed to micropython, pin PERFORM_ZNP_RESET_PIN is sampled instead.

The main reason for this is that different changes to the code require different handling.
If you made changes to device's "presentation" (added/removed clusters etc.), AF_REGISTER needs
to be called again and the only way to do this is to reset the module. You will also have to trigger
a device reconfiguration on the Controller (e.g. Home Assistant). This is usually enough. If for 
some reason it doesn't work, you'll have to remove the device from the Controller, instruct the
module to forget its network parameters on next reset, and reset the module. This can be done by
executing
```
./cfg.py 3 2
```
for python and
```
mpremote run mp_clear_config.py
```
for micropyhon.

If the changes do not affect the device's presentation, f.ex. you just implemented a cluster's
local command or the code threw an exception and you fixed it, then running the code without resetting
the module is fine.

### Random notes

* ZNP (zigbee network processor) is an API defined by TI
* ZCL (zigbee cluster library) are concepts defined by the Zigbee Alliance

* an IN cluster is a server, i.e. clients connect to it and write/read data from it
  (think relay, clients send it commands to turn it on or off))
* an OUT cluster is a client, think physical switch which, when toggled, sends its new state to
  a server somewhere (often the coordinator, but could be any other device in the network)

* although ZNP defines some 100+ various API calls, only 4 are actually needed to implement a functional End Device
* ZNP packets fall into 3 categories:
  * SREQ (sync request), a function call
  * SRSP (sync response), an ack that SREQ was successfully received
  * AREQ (async request), an unsolicited notification that something happened (think interrupt)

* to bring a ZNP device up:
  * SREQ:AF_REGISTER, to register the endpoints and clusters your device supports with the ZNP.
    The ZNP will advertise these clusters on the network by itself and only forward ZCL commands
    such as read_attr, write_attr, etc. to your device
  * SREQ:ZDO_STARTUP_FROM_APP, to start joining the network, either one that the device is already
    a part of from a previous pairing (whose parameters are stored in its NV memory) or,
    in case no network is stored, searching for a coordinator currently allowing join requests

* after successful setup, all communication is done via ZCL_FRAMEs:

  * ZCL_FRAME is encapsulated in an ZNP:AF_MESSAGE
  * ZNP:AF_MESSAGE contains src_addr, src_ep, dst_ep, cluster_id, and the payload (encapsulated ZCL_FRAME)
    * an incoming AF_MESSAGE is contained in an AREQ:AF_INCOMING_MSG
    * an outgoing AF_MESSAGE is sent via SREQ:AF_DATA_REQUEST and is confirmed by ZNP with AREQ:AF_DATA_CONFIRM
      a short while later, reporting the status of the handling of your message by the layers further down
      the ZB stack (within ZNP).
    * AF_DATA_REQUEST can have a transaction ID of your choosing which will be mirrored in the corresponding
      AF_DATA_CONFIRM. These IDs are ZNP layer only and have nothing to do with ZCL transaction IDs, which
      have their own for ZB stack purposes.

  * ZCL_FRAME contains transaction ID, command and command parameters (payload)
  * ZCL_FRAME command can be "global" or "local"
    * a global (generic) command must be supported by all clusters (read attr, write attr, etc.)
    * a local (specific) command is specific for that cluster type (f.ex. "toggle" for onoff cluster or
      "step color" for lighting color cluster). Most clusters don't even support local commands since
      everything can be accomplished by reading/writing attributes.
