
# ZNP EndDev demo - a python/micropython implementation of a Zigbee End Device using TI ZNP
# znp.py, TI Zigbee Network Processor constants and packet handling functions
# Written by Matej K. (oss@zmail.si)
# Licensed under the GNU Lesser General Public License v3.0 (LGPL-3.0)

import zcl


ZNP_SOF = 0xfe


class SREQ:
	MASK = (1<<5)
	SYS_VERSION = 0x0221
	SYS_RESET_REQ = 0x0041
	ZB_READ_CONFIGURATION = 0x0426
	ZB_WRITE_CONFIGURATION = 0x0526
	AF_REGISTER = 0x0024
	AF_DATA_REQUEST = 0x0124
	ZDO_STARTUP_FROM_APP = 0x4025


class AREQ:
	MASK = (2<<5)
	SYS_RESET_IND = 0x8041
	ZDO_STATE_CHANGE_IND = 0xc045
	AF_INCOMING_MSG = 0x8144
	AF_DATA_CONFIRM = 0x8044


class SRSP:
	MASK = (3<<5)
	SYS_VERSION = SREQ.SYS_VERSION | MASK
	ZB_READ_CONFIGURATION = SREQ.ZB_READ_CONFIGURATION | MASK
	ZB_WRITE_CONFIGURATION = SREQ.ZB_WRITE_CONFIGURATION | MASK
	AF_REGISTER = SREQ.AF_REGISTER | MASK
	ZDO_STARTUP_FROM_APP = SREQ.ZDO_STARTUP_FROM_APP | MASK
	AF_DATA_REQUEST = SREQ.AF_DATA_REQUEST | MASK


class CONFIG:
	ZCD_NV_LOGICAL_TYPE = 0x87
	ZCD_NV_PAN_ID = 0x83
	ZCD_NV_CHANLIST = 0x84
	ZCD_NV_POLL_RATE = 0x35
	ZCD_NV_STARTUP_OPTION = 0x03


def decode_sys_version_resp(b):
	if len(b) != 5:
		raise Exception('Invalid length')
	return {
		'transport_rev':b[0],
		'product':b[1],
		'major_rel':b[2],
		'minor_rel':b[3],
		'maintenance_rel':b[4]
	}


def decode_zb_read_configuration_resp(b):
	if (len(b) < 3) or (len(b) != b[2]+3):
		raise Exception('Invalid length')
	return {
		'status':b[0],
		'configid':b[1],
		'len':b[2],
		'value':b[3:]
	}


def decode_zb_write_configuration_resp(b):
	if len(b) != 1:
		raise Exception('Invalid length')
	return {
		'status':b[0]
	}


def decode_af_register_resp(b):
	if len(b) != 1:
		raise Exception('Invalid length')
	return {
		'status':b[0]
	}


def decode_zdo_startup_from_app_resp(b):
	if len(b) != 1:
		raise Exception('Invalid length')
	return {
		'status':b[0]
	}


def decode_sys_reset_ind(b):
	if len(b) != 6:
		raise Exception('Invalid length')
	return {
		'reason':b[0],
		'transport_rev':b[1],
		'product_id':b[2],
		'major_rel':b[3],
		'minor_rel':b[4],
		'hw_rev':b[5]
	}


def decode_zdo_state_change(b):
	if len(b) != 1:
		raise Exception('Invalid length')
	return {
		'state':b[0]
	}


def decode_af_incoming_msg(b):
	if (len(b) < 17) or (len(b) != b[16]+17+3): # 3 extra bytes?
		raise Exception('Invalid length')
	return {
		'group_id':int.from_bytes(b[0:2], 'little'),
		'cluster_id':int.from_bytes(b[2:4], 'little'),
		'src_addr':int.from_bytes(b[4:6], 'little'),
		'src_ep':b[6],
		'dst_ep':b[7],
		'was_bcast':b[8],
		'lqi':b[9],
		'sec_use':b[10],
		'timestamp':int.from_bytes(b[11:15], 'little'),
		'seq_num':b[15],
		'len':b[16],
		'data':b[17:17+b[16]]
	}


def decode_af_data_confirm(b):
	if len(b) != 3:
		raise Exception('Invalid length')
	return {
		'status':b[0],
		'ep':b[1],
		'trans_id':b[2]
	}


def decode_af_data_request_resp(b):
	if len(b) != 1:
		raise Exception('Invalid length')
	return {
		'status':b[0]
	}


packet_decode_functions = {
	SRSP.SYS_VERSION:decode_sys_version_resp,
	SRSP.ZB_READ_CONFIGURATION:decode_zb_read_configuration_resp,
	SRSP.ZB_WRITE_CONFIGURATION:decode_zb_write_configuration_resp,
	SRSP.AF_REGISTER:decode_af_register_resp,
	SRSP.ZDO_STARTUP_FROM_APP:decode_zdo_startup_from_app_resp,
	SRSP.AF_DATA_REQUEST:decode_af_data_request_resp,

	AREQ.SYS_RESET_IND:decode_sys_reset_ind,
	AREQ.ZDO_STATE_CHANGE_IND:decode_zdo_state_change,
	AREQ.AF_INCOMING_MSG:decode_af_incoming_msg,
	AREQ.AF_DATA_CONFIRM:decode_af_data_confirm,
}


def packet_decode(b):
	packet_id = int.from_bytes(b[0:2], 'little')
	if packet_id in packet_decode_functions:
		r = packet_decode_functions[packet_id](b[2:])
		r['packet_id'] = packet_id
		return r

	return False


def packet_encode(cmd, data=b''):
	r = bytearray()
	r.append(ZNP_SOF)
	r.append(len(data))
	r.extend(cmd.to_bytes(2, 'little'))
	r.extend(bytes(data))
	x = ZNP_SOF
	for b in r:
		x ^= b
	r.append(x)
	return r


def packet_rx_serial(ser):
	b = ser.read(1)
	if b == bytes([ZNP_SOF]):
		b = ser.read(1)
		if b:
			l = b[0]
			b = ser.read(2+l+1)
			if len(b) == 2+l+1:
				for d in b:
					l ^= d
				if not l:
					return b[:-1]
	return False


# endpoint_id, usually 1
# device_id, Zigbee HA Profile, 5.6 Device Descriptions
#            https://www.rfwireless-world.com/terminology/zigbee-profile-device-id-list
def packet_af_register(ep_id, dev_id, in_clusters, out_clusters):
	l = []
	l.append(ep_id)
	l.extend(zcl.HA_PROFILE_ID.to_bytes(2, 'little'))
	l.extend(dev_id.to_bytes(2, 'little'))
	l.append(1) # AppDevVer
	l.append(0) # Latency
	l.append(len(list(in_clusters)))
	for c in in_clusters:
		l.extend(c.to_bytes(2, 'little'))
	l.append(len(list(out_clusters)))
	for c in out_clusters:
		l.extend(c.to_bytes(2, 'little'))

	return packet_encode(SREQ.AF_REGISTER, l)

_static_trans_id = 0

def packet_af_data_request(d, z, flip_src_dst=False):
	global _static_trans_id
	_static_trans_id = (_static_trans_id + 1) & 0xff

	l = []
	if not flip_src_dst:
		l.extend(d['dst_addr'].to_bytes(2, 'little'))
		l.append(d['dst_ep'])
		l.append(d['src_ep'])
	else:
		l.extend(d['src_addr'].to_bytes(2, 'little'))
		l.append(d['src_ep'])
		l.append(d['dst_ep'])

	l.extend(d['cluster_id'].to_bytes(2, 'little'))
	l.append(_static_trans_id) # transaction ID (unrelated to TransSeqNumber?)
	l.append(0) # options
	l.append(0x10) # radius
	l.append(len(z))
	l.extend(z)
	return packet_encode(SREQ.AF_DATA_REQUEST, l)
