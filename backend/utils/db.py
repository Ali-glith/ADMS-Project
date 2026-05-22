import pyodbc

def get_db_connection():
    # Replace DESKTOP-JLSUHJT with your exact server name if needed
    server = 'DESKTOP-JLSUHJT' 
    database = 'LGU_Jodels'
    
    conn_str = (
        f'DRIVER={{ODBC Driver 17 for SQL Server}};'
        f'SERVER={server};'
        f'DATABASE={database};'
        f'Trusted_Connection=yes;'
    )
    
    try:
        conn = pyodbc.connect(conn_str)
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        return None