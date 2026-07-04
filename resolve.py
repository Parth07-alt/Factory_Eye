import sqlite3

def resolve_some():
    try:
        conn = sqlite3.connect('safety.db')
        cursor = conn.cursor()
        
        # Select 8 open observation IDs
        cursor.execute("SELECT id FROM observations WHERE status = 'Open' LIMIT 8")
        rows = cursor.fetchall()
        
        if rows:
            ids_to_update = [str(r[0]) for r in rows]
            id_list = ",".join(ids_to_update)
            
            cursor.execute(f"UPDATE observations SET status = 'Closed' WHERE id IN ({id_list})")
            conn.commit()
            print(f"Successfully resolved {len(ids_to_update)} incidents in the database.")
        else:
            print("No open incidents found.")
            
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    resolve_some()
