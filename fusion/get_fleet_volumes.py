#!/usr/bin/env python
"""
A script to retrieve and display storage volume information from a target system running Purity.

The script logs into a target Purity system using credentials provided via environment variables.
It retrieves volume information for each fleet member and outputs the results as a table or CSV,
depending on user input.

Functions:
    - getargs: Parse and return command line arguments.
    - main: Main execution function that manages session authentication, data retrieval,
      and table/CSV output.

Environment Variables:
    FA_TOKEN
        A valid access token for authentication with the target Purity system.

Command Line Arguments:
    -t, --target
        Required. Specifies the target system running Purity.
    --csv
        Optional. Path to save the output in CSV format. If not provided, outputs a table to the screen.
"""

import simplpure
from simplpure import Volume, SimpleFactory
import os
import argparse
from requests.exceptions import HTTPError
from tabulate import tabulate

def getargs() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument('-t', '--target',
                        required=True,
                        action='store',
                        help='Target system running Purity')
    parser.add_argument('--csv',
                        required=False,
                        action='store',
                        help='Output as CSV instead of printing a table to screen')
    args = parser.parse_args()
    return args


def main() -> None:
    args = getargs()

    target: str = args.target

    # Storing an access token as an environment variable here
    FA_TOKEN: str = os.environ["FA_TOKEN"]

    # Log into flash array
    fa = simplpure.Session.login(target, FA_TOKEN, ssl_verify=False)

    fleets = fa._request(uri="fleets", request_method="GET")
    my_fleet = fleets["items"][0]

    fleet_filter = {"fleet_name": my_fleet["name"]}
    members = fa._request(uri=f"fleets/members", request_method="GET", params=fleet_filter)

    factory = SimpleFactory(session=fa)

    volumes = []

    for member in members["items"]:
        # I found the best way so far because I have flashblades is to filter each member individually
        volume_filter = {"context_names": f"{member['member']['name']}"}
        try:
            payload = fa._request(uri="volumes", request_method="GET", params=volume_filter)
            member_volumes = (factory.create_list(Volume, payload["items"]))
            volumes.extend(member_volumes)
        except HTTPError:
            print(f"{member["member"]["name"]} is not a Purity/FA array. Skipping.")
            pass

    table = []
    for volume in volumes:
        table.append([volume.context_name, volume.name, volume.serial, volume.space_usage_percent])
    # If we want to output to a file we can, especially for a large environment otherwise will print a nice table
    if args.csv:
        with open(args.csv, "w") as f:
            tsv_content = tabulate(table, headers=["Context", "Volume ID", "Volume Serial", "Space Used"],
                                   tablefmt="csv")
            f.write(tsv_content)
    else:
        print(tabulate(table, headers=["Context", "Volume ID", "Volume Serial", "Space Used"],
                       tablefmt="grid"))

if __name__ == "__main__":
    main()