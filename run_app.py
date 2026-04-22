import sys
import os
import json

# Add target_repo to sys.path so we can import 'app'
sys.path.append(os.path.join(os.getcwd(), 'target_repo'))

from app.main import handle_request
from app.database import users

def print_menu():
    print("\n--- Zero-Trust App CLI ---")
    print("1. View Alice's Profile (as Alice)")
    print("2. View Bob's Profile (as Bob)")
    print("3. Attempt to view Bob's Profile (as Alice) - [Security Check]")
    print("4. Update Alice's Email")
    print("5. List all raw users in database")
    print("q. Quit")

def main():
    while True:
        print_menu()
        choice = input("\nSelect an option: ").strip().lower()

        if choice == '1':
            # Action, Auth ID, Target ID, Payload, Host
            res = handle_request('VIEW_USER', 1, 1, {}, 'localhost')
            print(f"\nResult: {json.dumps(res, indent=2)}")

        elif choice == '2':
            res = handle_request('VIEW_USER', 2, 2, {}, 'localhost')
            print(f"\nResult: {json.dumps(res, indent=2)}")

        elif choice == '3':
            print("\nAttempting unauthorized access...")
            res = handle_request('VIEW_USER', 1, 2, {}, 'localhost')
            print(f"\nResult: {json.dumps(res, indent=2)}")

        elif choice == '4':
            new_email = input("Enter new email for Alice: ").strip()
            res = handle_request('UPDATE_EMAIL', 1, 1, {'email': new_email}, 'localhost')
            print(f"\nResult: {json.dumps(res, indent=2)}")

        elif choice == '5':
            print("\nRaw Database State:")
            for u in users:
                print(u)

        elif choice == 'q':
            break
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    main()
