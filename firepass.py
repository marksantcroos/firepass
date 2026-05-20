#!/usr/bin/env python3

from argparse import ArgumentParser
from base64 import b64encode
from getpass import getpass
from hashlib import md5
import hmac
import requests
from secrets import token_hex
import sys
import xml.etree.ElementTree as ET

#
# Argument parsing
#
p = ArgumentParser()
p.add_argument("-s", "--server", help="F5 server (e.g.  https://vpn.f5.com)", required=True)
p.add_argument("-u", "--username", help="Username (will prompt if unspecified)")
p.add_argument("-p", "--password", help="Password (will prompt if unspecified)")
args = p.parse_args()

#
# Login credentials if not passed on the command line
#
if args.username is None:
    args.username = input("Username: ")
if args.password is None:
    args.password = getpass("Password: ")
if not args.server.startswith("https"):
    args.server = "https://" + args.server

#
# HMAC 64 byte secret, don't ask ...
#
key = bytes.fromhex("4342A2EE5E546D98BD24E014218C8B8DC18531BD538C4694B720043435367EDBF5DD67A9F6DA42B58D28B27710C39B1AB4CB386ACDAE4E08BD328D8A45B0B082")

#
# Request token from server
#
response = requests.get(args.server + "/my.logon.php3", params={"get_token": "1", "unique": token_hex(8)})
token = ET.fromstring(response.text).find("token").text

#
# Construct activation message
#
message = "session=&device_info=&agent_result=&token=" + token
client_data = b64encode((message + "&signature=" + b64encode(hmac.new(key, message.encode(), md5).digest()).decode()).encode())

#
# We construct the payload ourselves as there is a bug in the F5 server which
# can not handle escaping of the `=` padding character in the client_data if we
# would simply pass it as a dict and let request do the urlencoding on all
# fields.
#
payload = "username=" + requests.utils.quote(args.username) + "&password=" + requests.utils.quote(args.password) + "&client_data=" + client_data.decode()

#
#  Send activation message to server and deal with possible MFA activities out of band.
#
print("Waiting for authentication and MFA ...", file=sys.stderr)
response = requests.post(args.server + "/my.activation.php3", data=payload)

#
# Extract the cookie to be used with `--cookie=COOKIE` or `--cookie-on-stdin` for OpenConnect.
#
print("MRHSession=" + requests.utils.dict_from_cookiejar(response.cookies)["MRHSession"])
