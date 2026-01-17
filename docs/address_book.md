# Address Book

The RustDesk Python Client includes a built-in address book for managing connections with friendly names, phone numbers, and other metadata. This makes it easy to organize and connect to multiple RustDesk hosts.

## Overview

The address book allows you to:
- Store connection details (IP addresses or RustDesk IDs) with friendly names
- Associate contact information (phone numbers, email addresses)
- Organize connections with tags and notes
- Search and filter connections
- Connect to hosts using saved entries
- Import/export address book for backup or sharing

## Basic Usage

### Creating an Address Book

```python
from rustdesk_client import AddressBook, AddressBookEntry

# Create an address book (uses default location: ~/.rustdesk_address_book.json)
book = AddressBook()

# Or specify a custom location
from pathlib import Path
book = AddressBook(address_book_file=Path("my_connections.json"))
```

### Adding Entries

#### IP-Based Connection

```python
entry = AddressBookEntry(
    name="Office PC",
    connection_type="ip",
    address="192.168.1.100",
    port=21114,
    password="mypassword",
    phone_number="+1-555-0123",
    email="office@example.com",
    notes="Main office computer",
    tags=["work", "office"]
)

book.add_entry(entry)
```

#### ID-Based Connection

```python
entry = AddressBookEntry(
    name="Home Server",
    connection_type="id",
    address="123456789",  # RustDesk ID
    password="serverpass",
    phone_number="+1-555-0456",
    email="home@example.com",
    notes="Home file server",
    tags=["home", "server"]
)

book.add_entry(entry)
```

### Retrieving Entries

```python
# Get a specific entry by name
entry = book.get_entry("Office PC")
if entry:
    print(f"Address: {entry.address}")
    print(f"Phone: {entry.phone_number}")

# List all entries
all_entries = book.list_entries()
for entry in all_entries:
    print(f"{entry.name}: {entry.address}")

# Filter by connection type
ip_connections = book.list_entries(connection_type="ip")
id_connections = book.list_entries(connection_type="id")

# Filter by tags
work_connections = book.list_entries(tags=["work"])
```

### Updating Entries

```python
# Update one or more fields
book.update_entry(
    "Office PC",
    password="newpassword",
    phone_number="+1-555-9999"
)

# The entry's updated_at timestamp is automatically updated
```

### Deleting Entries

```python
book.delete_entry("Office PC")
```

### Searching Entries

```python
# Search by name, address, phone number, email, or notes
results = book.search_entries("office")
for entry in results:
    print(f"Found: {entry.name}")

# Search is case-insensitive
results = book.search_entries("192.168")
```

## Connecting via Address Book

### Using Python API

```python
from rustdesk_client import RustDeskClient, RustDeskIDClient, AddressBook

book = AddressBook()

# Connect to an IP-based entry
async with RustDeskClient.connect_from_address_book("Office PC") as client:
    await client.mouse.move_to(100, 200)
    await client.keyboard.type("Hello from Python!")

# Connect to an ID-based entry
async with RustDeskIDClient.connect_from_address_book(
    "Home Server",
    rendezvous_server="my-server.com"
) as client:
    await client.mouse.left_click()
```

### Using MCP Tools

The MCP server includes address book tools:

```python
# Add an entry
await addressbook_add_entry(
    name="Lab PC",
    connection_type="ip",
    address="10.0.0.50",
    port=21114,
    password="labpass",
    phone_number="+1-555-7777",
    tags="lab,testing"
)

# Get an entry
result = await addressbook_get_entry("Lab PC")

# List all entries
result = await addressbook_list_entries()

# Search entries
results = await addressbook_search_entries("lab")

# Connect using an entry
await addressbook_connect("Lab PC")

# Update an entry
await addressbook_update_entry(
    "Lab PC",
    phone_number="+1-555-8888",
    notes="Updated contact info"
)

# Delete an entry
await addressbook_delete_entry("Lab PC")
```

## Import/Export

### Exporting

```python
from pathlib import Path

# Export to a file
book.export_to_file(Path("backup.json"))
```

### Importing

```python
from pathlib import Path

# Import from a file
count = book.import_from_file(Path("backup.json"))
print(f"Imported {count} entries")

# Overwrite existing entries with same names
count = book.import_from_file(Path("backup.json"), overwrite=True)
```

### Export Format

The address book is exported as JSON:

```json
{
  "Office PC": {
    "name": "Office PC",
    "connection_type": "ip",
    "address": "192.168.1.100",
    "port": 21114,
    "password": "mypassword",
    "phone_number": "+1-555-0123",
    "email": "office@example.com",
    "notes": "Main office computer",
    "tags": ["work", "office"],
    "created_at": "2024-01-15T10:30:00",
    "updated_at": "2024-01-15T10:30:00"
  },
  "Home Server": {
    "name": "Home Server",
    "connection_type": "id",
    "address": "123456789",
    "port": 21114,
    "password": "serverpass",
    "phone_number": "+1-555-0456",
    "email": "home@example.com",
    "notes": "Home file server",
    "tags": ["home", "server"],
    "created_at": "2024-01-15T11:00:00",
    "updated_at": "2024-01-15T11:00:00"
  }
}
```

## Address Book Entry Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Friendly name for the connection |
| `connection_type` | string | Yes | Either "ip" or "id" |
| `address` | string | Yes | IP address or RustDesk ID |
| `port` | int | No | Port number (default: 21114) |
| `password` | string | No | Connection password |
| `phone_number` | string | No | Contact phone number |
| `email` | string | No | Contact email address |
| `notes` | string | No | Additional notes |
| `tags` | list[string] | No | Tags for categorization |
| `created_at` | string | Auto | ISO timestamp when entry was created |
| `updated_at` | string | Auto | ISO timestamp when entry was last updated |

## Storage Location

By default, the address book is stored at:
- `~/.rustdesk_address_book.json` on Linux/macOS
- `C:\Users\<username>\.rustdesk_address_book.json` on Windows

You can specify a custom location when creating the AddressBook instance.

## Security Considerations

**Important:** The address book stores passwords in plain text in the JSON file. Consider the following security best practices:

1. **File Permissions**: Ensure the address book file has appropriate permissions (e.g., `chmod 600` on Linux/macOS)
2. **Encryption**: For sensitive environments, consider encrypting the entire address book file
3. **Backup Security**: Keep backups in secure locations
4. **Environment Variables**: For automated scripts, consider using environment variables for passwords instead of storing them in the address book

## Advanced Usage

### Iteration

```python
# Iterate over entry names
for name in book:
    entry = book.get_entry(name)
    print(f"{name}: {entry.connection_type}")

# Check if entry exists
if "Office PC" in book:
    print("Office PC entry exists")

# Get number of entries
count = len(book)
print(f"Address book contains {count} entries")
```

### Clearing the Address Book

```python
# Remove all entries
book.clear()
```

### Using with Context Managers

```python
from rustdesk_client import RustDeskClient, AddressBook

book = AddressBook()

# The address book will be used for connection, but connection auto-closes
async with RustDeskClient.connect_from_address_book("Office PC", book) as client:
    # Do work
    await client.keyboard.type("Hello!")
    # Client automatically disconnects when exiting context
```

## Example: Complete Workflow

```python
import asyncio
from rustdesk_client import AddressBook, AddressBookEntry, RustDeskClient

async def main():
    # Create address book
    book = AddressBook()

    # Add entries
    book.add_entry(AddressBookEntry(
        name="Test Server",
        connection_type="ip",
        address="192.168.1.100",
        password="testpass",
        phone_number="+1-555-1234",
        tags=["testing"]
    ))

    # List all entries
    entries = book.list_entries()
    print(f"Address book has {len(entries)} entries")

    # Connect using address book
    async with RustDeskClient.connect_from_address_book("Test Server") as client:
        # Move mouse
        await client.mouse.move_to(500, 300)

        # Type text
        await client.keyboard.type("Connected via address book!")

        # Take screenshot
        await client.screen.capture_to_file("screenshot.png")

    # Search for entries
    results = book.search_entries("test")
    for entry in results:
        print(f"Found: {entry.name} ({entry.address})")

    # Export for backup
    book.export_to_file("addressbook_backup.json")

if __name__ == "__main__":
    asyncio.run(main())
```

## MCP Server Integration

All address book functionality is available through the MCP server. See the [MCP Server Documentation](MCP_SERVER.md) for details on using address book tools with AI assistants.

### Available MCP Tools

- `addressbook_add_entry`: Add a new entry
- `addressbook_get_entry`: Get entry details
- `addressbook_update_entry`: Update an existing entry
- `addressbook_delete_entry`: Delete an entry
- `addressbook_list_entries`: List all entries with optional filters
- `addressbook_search_entries`: Search entries
- `addressbook_connect`: Connect using an entry
- `addressbook_export`: Export address book to file
- `addressbook_import`: Import address book from file

## Troubleshooting

### Entry Already Exists

```python
# Use overwrite=True to replace existing entry
book.add_entry(entry, overwrite=True)
```

### Connection Type Mismatch

```python
# Make sure to use the correct client for the connection type
entry = book.get_entry("My PC")

if entry.connection_type == "ip":
    client = await RustDeskClient.connect_from_address_book("My PC")
elif entry.connection_type == "id":
    client = await RustDeskIDClient.connect_from_address_book("My PC")
```

### Missing Password

```python
entry = book.get_entry("My PC")
if entry.password is None:
    print("Warning: No password set for this entry")
    # Set password
    book.update_entry("My PC", password="newpass")
```
