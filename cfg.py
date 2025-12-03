#!/usr/bin/python3

import sys,serial
import znp


if  __name__ == '__main__':
	if len(sys.argv) < 2:
		print('usage: cfg.py config_id [value]')
		sys.exit(1)

	cfg_id = int(sys.argv[1], 0)
	ser = serial.Serial('/dev/ttyUSB0', 115200, timeout=0.1)
	try:
		if len(sys.argv) < 3:
			b = znp.packet_encode(znp.SREQ.ZB_READ_CONFIGURATION, [cfg_id])
		else:
			cfg_val = int(sys.argv[2], 0)
			b = znp.packet_encode(znp.SREQ.ZB_WRITE_CONFIGURATION, [cfg_id, 1, cfg_val])
		ser.write(b)
		b = znp.packet_rx_serial(ser)
		if b:
			p = znp.packet_decode(b)
			print(p)
		else:
			print('no response')

	finally:
		ser.close()
