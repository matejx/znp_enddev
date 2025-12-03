# micropython

import sys
import znp
from machine import UART

if  __name__ == '__main__':
	ser = UART(0, 115200, timeout=100)
	try:
		cfg_id = 3
		cfg_val = 2
		b = znp.packet_encode(znp.SREQ.ZB_WRITE_CONFIGURATION, [cfg_id, 1, cfg_val])
		ser.write(b)
		b = znp.packet_rx_serial(ser)
		if b:
			p = znp.packet_decode(b)
			print(p)
		else:
			print('no response')

	finally:
		pass
