#!/usr/bin/env python3
"""Check if port 9000 is free."""
import socket

s = socket.socket()
try:
    s.bind(('0.0.0.0', 9000))
    print('Port 9000 is FREE')
    s.close()
except OSError as e:
    print(f'Port 9000 is IN USE: {e}')
    s.close()
