
# ZNP EndDev demo - a python/micropython implementation of a Zigbee End Device using TI ZNP
# zcl.py, Zigbee Cluster Library constants and packet handling functions
# Written by Matej K. (oss@zmail.si)
# Licensed under the GNU Lesser General Public License v3.0 (LGPL-3.0)

import sys

HA_PROFILE_ID = 0x0104

class DEVICE_ID:
	ONOFF_SWITCH = 0
	LEVEL_CTL_SWITCH = 1
	ONOFF_OUTPUT = 2
	LEVEL_CTL_OUTPUT = 3
	SCENE_SELECTOR = 4
	CONFIG_TOOL = 5
	REMOTE_CTL = 6
	COMBINED_INTF = 7
	RANGE_EXTEND = 8
	MAINS_OUTLET = 9

	ONOFF_LIGHT = 0x0100
	DIM_LIGHT = 0x0101
	COLOR_DIM_LIGHT = 0x0102
	ONOFF_LIGHT_SW = 0x0103
	DIM_SW = 0x0104
	COLOR_DIM_SW = 0x0105
	LIGHT_SENSOR = 0x0106
	OCCUPANCY_SENSOR = 0x0107

	SHADE = 0x0200
	SHADE_CTL = 0x0201

	HVAC_UNIT = 0x0300
	THERMOSTAT = 0x0301
	TEMP_SENS = 0x0302
	PUMP = 0x0303
	PUMP_CTL = 0x0304
	PRESS_SENS = 0x0305
	FLOW_SENS = 0x0306


class DATATYPE: # 2.6.1
	DATA8 = 8
	DATA16 = 9
	DATA32 = 0x0b
	DATA64 = 0x0f

	BOOL = 0x10

	MAP8 = 0x18
	MAP16 = 0x19
	MAP32 = 0x1b
	MAP64 = 0x1f

	UINT8 = 0x20
	UINT16 = 0x21
	UINT32 = 0x23
	UINT64 = 0x27

	INT8 = 0x28
	INT16 = 0x29
	INT32 = 0x2b
	INT64 = 0x2f

	ENUM8 = 0x30
	ENUM16 = 0x31

	STRING = 0x42

	TOD = 0xe0
	DATE = 0xe1
	UTC = 0xe2

	EUI64 = 0xf0

	def is_analog(t):
		return (0x20<=t<=0x2f)or(0x38<=t<=0x3a)or(0xe0<=t<=0xe2)

	def is_signed(t):
		signed = [DATATYPE.INT8, DATATYPE.INT16, DATATYPE.INT32, DATATYPE.INT64]
		return t in signed

	def len(t):
		if   t in [DATATYPE.INT8, DATATYPE.UINT8, DATATYPE.DATA8, DATATYPE.ENUM8, DATATYPE.MAP8, DATATYPE.BOOL]:
			return 1
		elif t in [DATATYPE.INT16, DATATYPE.UINT16, DATATYPE.DATA16, DATATYPE.ENUM16, DATATYPE.MAP16]:
			return 2
		elif t in [DATATYPE.INT32, DATATYPE.UINT32, DATATYPE.DATA32, DATATYPE.MAP32, DATATYPE.UTC]:
			return 4
		elif t in [DATATYPE.INT64, DATATYPE.UINT64, DATATYPE.DATA64, DATATYPE.MAP64, DATATYPE.EUI64]:
			return 8
		else:
			return False


class CLUSTER_ID: # 3.1.2
	BASIC = 0
	POWER_CFG = 1
	DEV_TEMP_CFG = 2
	IDENTIFY = 3
	GROUPS = 4
	SCENES = 5
	ONOFF = 6
	ONOFF_CFG = 7
	LEVEL_CTL = 8
	ALARMS = 9
	TIME = 0x0a
	RSSI = 0x0b
	ANA_IN = 0x0c
	ANA_OUT = 0x0d
	ANA_VAL = 0x0e
	BINARY_IN = 0x0f
	BINARY_OUT = 0x10
	BINARY_VAL = 0x11
	MULTI_INPUT = 0x12
	MULTI_OUT = 0x13
	MULTI_VAL = 0x14
	OTA = 0x19
	POWER_PROF = 0x1a
	PWM = 0x1c
	POLL_CTL = 0x20
	KEEP_ALIVE = 0x25

	ILLUM_MEAS = 0x0400
	ILLUM_LEVEL = 0x0401
	TEMP_MEAS = 0x0402
	PRESS_MEAS = 0x0403
	FLOW_MEAS = 0x0404
	RELHUM_MEAS = 0x0405
	OCCUP_SENS = 0x0406
	ELEC_MEAS = 0x0b04


cluster_basic_dt = {
	0: DATATYPE.DATA8,
	1: DATATYPE.DATA8,
	2: DATATYPE.DATA8,
	3: DATATYPE.DATA8,
	4: DATATYPE.STRING,
	5: DATATYPE.STRING,
	6: DATATYPE.STRING,
	7: DATATYPE.ENUM8,
	0x4000: DATATYPE.STRING,
}


cluster_power_cfg_dt = {
	0: DATATYPE.UINT16,
	1: DATATYPE.UINT8,

	0x10: DATATYPE.MAP8,
	0x11: DATATYPE.UINT16,
	0x12: DATATYPE.UINT16,
	0x13: DATATYPE.UINT16,

	0x20: DATATYPE.UINT8,
	0x21: DATATYPE.UINT8,

	0x30: DATATYPE.STRING,
	0x31: DATATYPE.ENUM8,
	0x32: DATATYPE.UINT16,
	0x33: DATATYPE.UINT8,
	0x34: DATATYPE.UINT8,
	0x35: DATATYPE.MAP8,
	0x36: DATATYPE.UINT8,
	0x37: DATATYPE.UINT8,
	0x38: DATATYPE.UINT8,
	0x39: DATATYPE.UINT8,
	0x3a: DATATYPE.UINT8,
	0x3b: DATATYPE.UINT8,
	0x3c: DATATYPE.UINT8,
	0x3d: DATATYPE.UINT8,
	0x3e: DATATYPE.MAP32,
}


cluster_identify_dt = {
	0: DATATYPE.UINT16,
}


cluster_groups_dt = {
	0: DATATYPE.MAP8,
}


cluster_scenes_dt = {
	0: DATATYPE.UINT8,
	1: DATATYPE.UINT8,
	2: DATATYPE.UINT16,
	3: DATATYPE.BOOL,
	4: DATATYPE.MAP8,
	5: DATATYPE.EUI64,
}


cluster_onoff_dt = {
	0: DATATYPE.BOOL,
	0x4000: DATATYPE.BOOL,
	0x4001: DATATYPE.UINT16,
	0x4002: DATATYPE.UINT16,
	0x4003: DATATYPE.ENUM8,
}


cluster_level_ctl_dt = {
	0: DATATYPE.UINT8,
	1: DATATYPE.UINT16,
	0x10: DATATYPE.UINT16,
	0x11: DATATYPE.UINT8,
	0x12: DATATYPE.UINT16,
	0x13: DATATYPE.UINT16,
	0x14: DATATYPE.UINT16,
}


cluster_alarms_dt = {
	0: DATATYPE.UINT16,
}


cluster_time_dt = {
	0: DATATYPE.UTC,
	1: DATATYPE.MAP8,
	2: DATATYPE.INT32,
	3: DATATYPE.UINT32,
	4: DATATYPE.UINT32,
	5: DATATYPE.INT32,
	6: DATATYPE.UINT32,
	7: DATATYPE.UINT32,
	8: DATATYPE.UTC,
	9: DATATYPE.UTC,
}


cluster_temp_meas_dt = {
	0: DATATYPE.INT16,
	1: DATATYPE.INT16,
	2: DATATYPE.INT16,
	3: DATATYPE.UINT16,
}


cluster_illum_meas_dt = {
	0: DATATYPE.UINT16,
	1: DATATYPE.UINT16,
	2: DATATYPE.UINT16,
	3: DATATYPE.UINT16,
	4: DATATYPE.ENUM8,
}


ATTR_DATA_TYPE = {
	CLUSTER_ID.BASIC: cluster_basic_dt,
	CLUSTER_ID.POWER_CFG: cluster_power_cfg_dt,
	CLUSTER_ID.IDENTIFY: cluster_identify_dt,
	CLUSTER_ID.GROUPS: cluster_groups_dt,
	CLUSTER_ID.SCENES: cluster_scenes_dt,
	CLUSTER_ID.ONOFF: cluster_onoff_dt,
	CLUSTER_ID.LEVEL_CTL: cluster_level_ctl_dt,
	CLUSTER_ID.ALARMS: cluster_alarms_dt,
	CLUSTER_ID.TIME: cluster_time_dt,
	CLUSTER_ID.TEMP_MEAS: cluster_temp_meas_dt,
	CLUSTER_ID.ILLUM_MEAS: cluster_illum_meas_dt,
}


class GLOBAL_CMD: # 2.5
	READ_ATTRS = 0
	READ_ATTRS_RESP = 1
	WRITE_ATTRS = 2
	WRITE_ATTRS_UNDIV = 3
	WRITE_ATTRS_RESP = 4
	WRITE_ATTRS_NO_RESP = 5
	CONFIG_REPORTING = 6
	CONFIG_REPORTING_RESP = 7
	READ_REP_CONFIG = 8
	READ_REP_CONFIG_RESP = 9
	REPORT_ATTRS = 10
	DEFAULT_RESP = 11
	DISCOVER_ATTRS = 12
	DISCOVER_ATTRS_RESP = 13
	READ_ATTRS_STRUC = 14
	WRITE_ATTRS_STRUC = 15
	WRITE_ATTRS_STRUC_RESP = 16
	DISCOVER_CMDS_RCVD = 17
	DISCOVER_CMDS_RCVD_RESP = 18
	DISCOVER_CMDS_GEN = 19
	DISCOVER_CMDS_GEN_RESP = 20
	DISCOVER_ATTRS_EXT = 21
	DISCOVER_ATTRS_EXT_RESP = 22


class FCF_BITMASK: # 2.4.1.1
	FRAME_TYPE = 0x01
	MAN_SPEC = 0x04
	DIRECTION = 0x08
	DISABLE_DEF_RESP = 0x10


class STATUS: # 2.6.3
	SUCCESS = 0
	FAILURE = 1
	UNSUP_CLUSTER_COMMAND = 0x81
	UNSUP_GENERAL_COMMAND = 0x82
	UNSUPPORTED_ATTRIBUTE = 0x86
	INVALID_VALUE = 0x87
	READ_ONLY = 0x88
	INVALID_DATA_TYPE = 0x8d


def enum2str(e, n):
	for k,v in e.__dict__.items():
		if k.startswith('__'):
			continue
		if v == n:
			return k
	return str(n)


def decode_frame(b):
	if len(b) < 3:
		raise Exception('Invalid length')
	if b[0] & 0x04:
		raise Exception('Manufacturer specific frames not supported')
	return {
		'control':b[0],
		'seq_num':b[1],
		'cmd':b[2],
		'payload':b[3:]
	}


_static_trans_id = 0

def encode_frame(d, flip_dir=False, gen_id=False):
	global _static_trans_id
	if gen_id:
		_static_trans_id = (_static_trans_id + 1) & 0xff
		d['seq_num'] = _static_trans_id

	r = bytearray()
	r.append(d['control'] ^ (FCF_BITMASK.DIRECTION if flip_dir else 0))
	r.append(d['seq_num'])
	r.append(d['cmd'])
	r.extend(bytes(d['payload']))
	return r


def _encode_data(data, data_type):
	b = bytearray()
	b.append(data_type)
	data_len = DATATYPE.len(data_type)
	if data_len:
		if sys.implementation.name == 'micropython': # does not support signed named parameter
			b.extend(data.to_bytes(data_len, 'little'))
		else:
			b.extend(data.to_bytes(data_len, 'little', signed=DATATYPE.is_signed(data_type)))
	elif data_type == DATATYPE.STRING:
		b.append(len(data))
		b.extend(data.encode('ascii'))
	else:
		raise Exception('unknown data type')
	return b


def _decode_data(b, remove_data=False):
	data_type = b[0]
	data_len = 0
	data_len = DATATYPE.len(data_type)
	if data_len:
		data_val = int.from_bytes(b[1:1+data_len], 'little')
	elif data_type == DATATYPE.STRING:
		strlen = b[1]
		data_val = b[2:2+strlen].decode('ascii')
		data_len = 1 + len(data_val)
	else:
		raise Exception('unknown data type', data_type)
	if remove_data:
		b[:] = b[1+data_len:]
	return (data_val, data_type)


def process_command(endpoint, cluster, z, zbd):
	direction = z['control'] & FCF_BITMASK.DIRECTION
	local_cmd = z['control'] & FCF_BITMASK.FRAME_TYPE

	if local_cmd: # local command (specific to cluster type)
		if cluster in [CLUSTER_ID.IDENTIFY, CLUSTER_ID.ONOFF, CLUSTER_ID.GROUPS]:
			print('rx local command ep {} cluster {} cmd'.format(endpoint, enum2str(CLUSTER_ID, cluster)), z['cmd'])
			r = zbd.cluster_local_cmd(endpoint, cluster, z['cmd'], z['payload'])
			if z['control'] & FCF_BITMASK.DISABLE_DEF_RESP:
				return b''
			z['control'] &= FCF_BITMASK.DIRECTION # set control to 0, but keep the direction bit
			z['payload'] = [z['cmd'], STATUS.SUCCESS]
			z['cmd'] = GLOBAL_CMD.DEFAULT_RESP
			for k in r.keys():
				z[k] = r[k]
			return encode_frame(z, True)

		else:
			print('unsupported local command ep {} cluster {}'.format(endpoint, enum2str(CLUSTER_ID, cluster)), z)

	else: # global command
		if z['cmd'] == GLOBAL_CMD.READ_ATTRS:
			attr_list = []
			p = bytearray(z['payload'])
			while p:
				attr = int.from_bytes(p[:2], 'little')
				attr_list.append(attr)
				p = p[2:]
			print('rx global read attrs ep {} cluster {} attrs'.format(endpoint, enum2str(CLUSTER_ID, cluster)), attr_list)
			p = []
			for attr in attr_list:
				p.extend(attr.to_bytes(2, 'little'))
				try:
					attr_val = zbd.read_attr(endpoint, direction, cluster, attr)
					attr_dt  = ATTR_DATA_TYPE[cluster][attr]
					p.append(STATUS.SUCCESS) # status
					p.extend(_encode_data(attr_val, attr_dt))
				except Exception as e:
					print('exception', e)
					p.append(STATUS.UNSUPPORTED_ATTRIBUTE)
					print('unsupported attribute', z)
			z['cmd'] = GLOBAL_CMD.READ_ATTRS_RESP
			z['payload'] = p
			return encode_frame(z, True)

		elif z['cmd'] in [GLOBAL_CMD.WRITE_ATTRS, GLOBAL_CMD.WRITE_ATTRS_NO_RESP]:
			attr_dict = {}
			p = bytearray(z['payload'])
			while p:
				attr = int.from_bytes(p[:2], 'little')
				p = p[2:]
				attr_dict[attr] = _decode_data(p, True)
			print('rx global write attrs ep {} cluster {} attrs'.format(endpoint, enum2str(CLUSTER_ID, cluster)), attr_dict.keys())
			p = []
			for attr, attr_dt_val in attr_dict.items():
				if attr_dt_val[1] != ATTR_DATA_TYPE[cluster][attr]:
					p.append(STATUS.INVALID_DATA_TYPE)
					p.extend(attr.to_bytes(2, 'little'))
					continue
				try:
					zbd.write_attr(endpoint, direction, cluster, attr, attr_dt_val[0])
				except Exception as e:
					print('exception', e)
					p.append(STATUS.UNSUPPORTED_ATTRIBUTE)
					p.extend(attr.to_bytes(2, 'little'))
					continue
			if z['cmd']  == GLOBAL_CMD.WRITE_ATTRS_NO_RESP:
				return b''
			if not p: # if no errors, include a single SUCCESS with no attr id (2.5.3.3)
				p.append(STATUS.SUCCESS)
			z['cmd'] = GLOBAL_CMD.WRITE_ATTRS_RESP
			z['payload'] = p
			return encode_frame(z, True)

		elif z['cmd'] == GLOBAL_CMD.CONFIG_REPORTING:
			attr_dict = {}
			p = bytearray(z['payload'])
			while p:
				dire = p[0]
				attr = int.from_bytes(p[1:1+2], 'little')
				if dire == 0: # data type, min rep intrvl, max rep intrvl, rep change
					dt = p[3]
					minri = int.from_bytes(p[4:4+2], 'little')
					maxri = int.from_bytes(p[6:6+2], 'little')
					p = p[8:]
					repchg = 0
					if DATATYPE.is_analog(dt): # if data type is analog, record includes reportable change
						p = bytearray([dt]) + p
						repchg = _decode_data(p, True)[0]
					attr_dict[attr] = {'direction':dire, 'data_type':dt, 'min_rep_intvl':minri, 'max_rep_intvl':maxri, 'rep_chg':repchg}
				else: # timeout period
					tmo = int.from_bytes(p[3:3+2], 'little')
					p = p[5:]
					attr_dict[attr] = {'direction':dire, 'timeout':tmo}
			print('rx global config reporting ep {} cluster {} attrs'.format(endpoint, enum2str(CLUSTER_ID, cluster)), attr_dict)
			p = []
			for attr, attr_rec in attr_dict.items():
				if attr_rec['direction']:
					p.append(STATUS.SUCCESS)
					p.append(1)
				else:
					r = zbd.config_reporting(endpoint, cluster, attr, attr_rec)
					p.append(r)
					p.append(0)
				p.extend(attr.to_bytes(2, 'little'))
			z['cmd'] = GLOBAL_CMD.CONFIG_REPORTING_RESP
			z['payload'] = p
			return encode_frame(z, True)

		elif z['cmd'] == GLOBAL_CMD.DEFAULT_RESP:
			print('rx default response, ep {} cluster {} cmd {} status {}'.format(endpoint, enum2str(CLUSTER_ID, cluster), z['payload'][0], z['payload'][1]))

		else:
			print('unsupported global command, ep {}, cluster {}'.format(endpoint, enum2str(CLUSTER_ID, cluster)), z)

	return False
