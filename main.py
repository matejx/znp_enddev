#!/usr/bin/python3

# ZNP EndDev demo - a python/micropython implementation of a Zigbee End Device using TI ZNP
# enddev.py, main file
# Written by Matej K. (oss@zmail.si)
# Licensed under the GNU Lesser General Public License v3.0 (LGPL-3.0)

import sys,time
import znp,zcl

if sys.implementation.name == 'micropython':
	import machine
	PERFORM_ZNP_RESET_PIN = 17
	IDENTIFY_LED_PIN = 22
	ONOFF_PIN = 14
else:
	import serial

ep1_cluster_basic = {
	0: 8, # ZCLVersion
	1: 1, # ApplicationVersion
	2: 1, # StackVersion
	3: 1, # HWversion
	4: 'Mfr', # ManufacturerName
	5: 'EndDev demo', # ModelIdentifier
	6: '2024-11-03', # DateCode
	7: 4, # PowerSource
	0x4000: 'v1.0', # SWbuildID
}

ep1_cluster_power_cfg = {
	0: 240, # MainsVoltage
	1: 50, # MainsFrequency
	0x10: 0, # MainsAlarmMask
	0x11: 0, # MainsVoltageMinThr
	0x12: 0, # MainsVoltageMaxThr
	0x13: 0, # MainsVoltageDwellTripPt
	0x20: 33, # BatteryVoltage
	0x21: 90*2, # BatteryPercentRemaining
	0x30: 'X', # BatteryManufacturer
	0x31: 1, # BatterySize
	0x32: 100, # BatteryAHrRating
	0x33: 1, # BatteryQuantity
}

ep1_cluster_identify = {
	0: 0, # IdentifyTime
}

ep1_cluster_groups = {
	0: 0, # NameSupport
}

ep1_cluster_scenes = {
	0: 0, # SceneCount
	1: 0, # CurrentScene
	2: 0, # CurrentGroup
	3: 0, # SceneValid
	4: 0, # NameSupport
	5: 0, # LastConfiguredBy
}

ep1_cluster_onoff = {
	0: 0, # OnOff
	0x4000: 0, # GlobalSceneControl
	0x4001: 0, # OnTime
	0x4002: 0, # OffTime
	0x4003: 0,  # StartUpOnOff
}

ep1_cluster_time = {
	0: 0, # Time
	1: 0, # TimeStatus
	2: 0, # TimeZone
	3: 0, # DstStart
	4: 0, # DstEnd
	5: 0, # DstShift
	6: 0, # StandardTime
	7: 0, # LocalTime
	8: 0, # LastSetTime
	9: 0, # ValidUntilTime
}

ep1_cluster_temp_meas = {
	0: 23*100, # MeasuredValue
	1: -10*100, # MinMeasuredValue
	2: 60*100, # MaxMeasuredValue
	3: 1*100, # Tolerance
}

ep1_cluster_illum_meas = {
	0: 28130, # MeasuredValue
	1: 1, # MinMeasuredValue
	2: 50000, # MaxMeasuredValue
	3: 5, # Tolerance
	4: 1, # LightSensorType
}

class EndDevice:
	def __init__(self, eps):
		self.endpoints = eps
		self.reporting = {}
		self.identify_until = 0

	def read_attr(self, ep, dire, clu, attr):
		return self.endpoints[ep]['input'][clu][attr]

	def write_attr(self, ep, dire, clu, attr, value):
		self.endpoints[ep]['input'][clu][attr] = value

	def config_reporting(self, ep, clu, attr, values):
		values['last'] = time.time()
		self.reporting[(ep,clu,attr)] = values
		return zcl.STATUS.SUCCESS

	def cluster_local_cmd(self, ep, clu, cmd, payload):
		if clu == zcl.CLUSTER_ID.IDENTIFY:
			if cmd == 0:
				t = int.from_bytes(payload, 'little')
				self.identify_until = time.time() + t
				print('IDENTIFY', t)
				return {}
			elif cmd == 0x40:
				return {}

		if clu == zcl.CLUSTER_ID.GROUPS:
			if cmd == 2:
				return {
					'cmd':2,
					'payload':[1,0]
				}

		if clu == zcl.CLUSTER_ID.ONOFF:
			if cmd == 0:
				zbd.endpoints[ep]['input'][clu][0] = 0
				print('ONOFF: OFF')
			elif cmd == 1:
				zbd.endpoints[ep]['input'][clu][0] = 1
				print('ONOFF: ON')
			elif cmd == 2:
				zbd.endpoints[ep]['input'][clu][0] ^= 1
				print('ONOFF: TOGGLE')
			return {}

		print('TBI: enddev.py:cluster_local_cmd() ')
		return {}

zbd = EndDevice({
	1: {
		'dev_type':zcl.DEVICE_ID.ONOFF_SWITCH,
		'input':{
			zcl.CLUSTER_ID.BASIC:ep1_cluster_basic,
			zcl.CLUSTER_ID.POWER_CFG:ep1_cluster_power_cfg,
			zcl.CLUSTER_ID.IDENTIFY:ep1_cluster_identify,
			zcl.CLUSTER_ID.GROUPS:ep1_cluster_groups,
			zcl.CLUSTER_ID.SCENES:ep1_cluster_scenes,
			zcl.CLUSTER_ID.ONOFF:ep1_cluster_onoff,
			zcl.CLUSTER_ID.TIME:ep1_cluster_time,
			zcl.CLUSTER_ID.ILLUM_MEAS:ep1_cluster_illum_meas,
			zcl.CLUSTER_ID.TEMP_MEAS:ep1_cluster_temp_meas,
		},
		'output': {
		}
	}
})

if __name__ == '__main__':

	if sys.implementation.name == 'micropython':
		ser = machine.UART(0, 115200, timeout=100)
		identify_led = machine.Pin(IDENTIFY_LED_PIN, machine.Pin.OUT)
		identify_led.value(0)
		onoff_pin = machine.Pin(ONOFF_PIN, machine.Pin.OUT)
		onoff_pin.value(0)
		pin = machine.Pin(PERFORM_ZNP_RESET_PIN, machine.Pin.IN, machine.Pin.PULL_UP)
		time.sleep_ms(10)
		if not pin.value():
			sys.argv.append('reset')
	else:
		ser = serial.Serial('/dev/ttyUSB0', 115200, timeout=0.1)

	try:
		if 'reset' in sys.argv:
			print('Resetting ZNP')
			b = znp.packet_encode(znp.SREQ.SYS_RESET_REQ, [0])
			ser.write(b)

		zdo_state = 0

		while True:
			b = znp.packet_rx_serial(ser)
			if b:
				d = znp.packet_decode(b)
				if d:
					if d['packet_id'] == znp.AREQ.SYS_RESET_IND: # reset indication, register endpoints
						print('sys_reset_ind')
						b = znp.packet_af_register(1, zbd.endpoints[1]['dev_type'], zbd.endpoints[1]['input'].keys(), zbd.endpoints[1]['output'].keys())
						ser.write(b)

					elif d['packet_id'] == znp.SRSP.AF_REGISTER: # register endpoints response, start stack
						print('af_register')
						if d['status'] != 0:
							raise Exception('af_register status != 0')
						b = znp.packet_encode(znp.SREQ.ZDO_STARTUP_FROM_APP, [0])
						ser.write(b)

					elif d['packet_id'] == znp.SRSP.ZDO_STARTUP_FROM_APP: # start stack response
						print('zdo_startup_from_app')
						if d['status'] == 2:
							raise Exception('zdo_startup_from_app status == 2')

					elif d['packet_id'] == znp.AREQ.ZDO_STATE_CHANGE_IND:
						zdo_state = d['state']
						print('zdo_state_change', d)

					elif d['packet_id'] == znp.AREQ.AF_INCOMING_MSG:
						zdo_state = 6
						#print('af_incoming_msg', d)
						z = zcl.decode_frame(d['data'])
						#print('zcl_frame', z)
						r = zcl.process_command(d['dst_ep'], d['cluster_id'], z, zbd)
						if r:
							#zz = zcl.decode_frame(r)
							#print('zcl_resp ', zz)
							b = znp.packet_af_data_request(d, r, True)
							#print('af_data_request: ', b.hex(' '))
							ser.write(b)

					elif d['packet_id'] == znp.SRSP.AF_DATA_REQUEST: # sync ack for AF_DATA_REQUEST
						#print('af_data_request', d)
						if d['status'] != 0:
							raise Exception('af_data_request status != 0')

					elif d['packet_id'] == znp.AREQ.AF_DATA_CONFIRM: # async ack for AF_DATA_REQUEST
						#print('af_data_confirm', d)
						if d['status'] != 0:
							raise Exception('af_data_confirm status != 0')

					else:
						print('unhandled packet:', d)

				else:
					print('unknown packet:', b.hex(' '))

			if zdo_state == 6: # DEV_END_DEVICE
				for k,v in zbd.reporting.items():
					if time.time() > v['last'] + v['max_rep_intvl']/4:
						zbd.reporting[k]['last'] = time.time()
						print('reporting', k)
						p = bytearray() # attribute report (2.5.11.1)
						p.extend(k[2].to_bytes(2, 'little')) # attribute ID
						p.extend(zcl._encode_data(zbd.endpoints[k[0]]['input'][k[1]][k[2]], v['data_type']))
						d = {'control':0, 'seq_num':0, 'cmd':zcl.GLOBAL_CMD.REPORT_ATTRS, 'payload':p}
						z = zcl.encode_frame(d, False, True)
						d = {'dst_addr':0, 'src_ep':k[0], 'dst_ep':1, 'cluster_id':k[1]}
						b = znp.packet_af_data_request(d, z, False)
						ser.write(b)
						break

			identify_led.value(zbd.identify_until > time.time())
			onoff_pin.value(zbd.endpoints[1]['input'][zcl.CLUSTER_ID.ONOFF][0])
	finally:
		if hasattr(ser, 'close'): # micropython doesn't
			ser.close()
