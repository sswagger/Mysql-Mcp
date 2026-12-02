import os
from fastmcp import FastMCP
from dotenv import load_dotenv
import mysql.connector
import re

load_dotenv()
db_name = os.getenv('DATABASE', 'statsDb')
app = FastMCP(
	"Restaurant DB MCP Server",
	instructions="An MCP server that connects to a mySQL database. When referencing a table name or a column name, you must use backticks (`) to denote them."
)

@app.tool(
	name="create_table",
	description="creates a table in the database"
)
async def create_table(table_name: str, columns: list[str], max_nane_len: int=30, max_num_columns: int=50) -> str:
	"""
	creates a new table in the database

	:param table_name: (str) the name of the table
	:param columns: (list[str]) the list of column names; list item example: `MyCol VARCHAR(50)`
	:param max_nane_len: (int=30) the max length of a name; only override default if user explicitly tells you to
	:param max_num_columns: (int=50) the max number of columns allowed in a table; only override default if user explicitly tells you to

    :return: str a success message or failure message
	"""
	# validate input
	if 0 > max_nane_len > 500:
		return f"invalid max_nane_len: {max_nane_len}"
	if 0 > max_num_columns > 500:
		return f"invalid max_num_col: {max_num_columns}"
	if len(table_name) > max_nane_len:
		return f"table name too long: {table_name}\nmax: {max_nane_len}"
	if len(columns) > max_num_columns:
		return f"Too many columns: {columns}\nmax: {max_num_columns}"
	for i in columns:
		result = re.fullmatch(r"^[a-zA-Z0-9]+\s([A-Z]+(\([\d,\s]+\))?\s?)+$", i)
		if result is None:
			return f"invalid column name: {i}\nmust match the following regex: " + r"^[a-zA-Z0-9]+\s([A-Z]+(\([\d,\s]+\))?\s?)+$"
		if len(i) > max_nane_len:
			return f"column name too long: {i}\nmax: {max_nane_len}"

	# build sql
	sql = f"CREATE TABLE IF NOT EXISTS {table_name} ({', '.join(columns)});"

	# connect to db
	conn = mysql.connector.connect(
		host="mysql",
		port=3306,
		user="root",
		password="root",
		database=db_name
	)
	cursor = conn.cursor()
	cursor.execute(sql)

	results = cursor.fetchall()
	# Convert tuples to lists and handle different data types
	response = []
	for row in results:
		response.append([])
		for item in row:
			try:
				response[-1].append(item)
			except Exception:
				continue
	cursor.close()
	conn.close()

	# if there's a response from the database then return that
	if response:
		return f"{response}"
	else:
		return "success: table created"

@app.tool(
	name="get_tables",
	description="returns a list of all the database's tables and their columns"
)
async def get_tables() -> list[dict[str, str | list]]:
	"""
	returns a list of all the database's tables and their columns

    :return: list[dict[str, str | list]] a list of objects with the table_name and list of columns
	"""
	conn = mysql.connector.connect(
		host="mysql",
		port=3306,
		user="root",
		password="root",
		database=db_name
	)
	cursor = conn.cursor()
	cursor.execute("SHOW TABLES;")

	results = cursor.fetchall()
	# Convert tuples to lists and handle different data types
	response = []
	for row in results:
		for item in row:
			try:
				response.append({"table_name": str(item)})
			except Exception:
				continue

	for table in response:
		cursor.execute(f"SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME='{table['table_name']}';")
		results = cursor.fetchall()
		table["columns"] = []
		for row in results:
			for item in row:
				try:
					table["columns"].append(item)
				except Exception:
					continue

	cursor.close()
	conn.close()
	return response

@app.tool(
	name="rename_table",
	description="renames a table in the database"
)
async def rename_table(old_table_name: str, new_table_name: str) -> str:
	"""
	renames a table in the database

	:param old_table_name: (str) the table's old name
	:param new_table_name: (str) the table's new name
	:return: (str) success or fail with a message
	"""
	try:
		conn = mysql.connector.connect(
			host="mysql",
			port=3306,
			user="root",
			password="root",
			database=db_name
		)
		cursor = conn.cursor()

		cursor.execute(f"RENAME TABLE {old_table_name} TO {new_table_name};")
		conn.commit()
		cursor.close()
		conn.close()

		return "success"
	except Exception as ex:
		return f"failed to execute sql: {ex}"

@app.tool(
	name="create_table",
	description="creates a table in the database"
)
async def delete_table(table_name: str, user_explicit: bool=False) -> str:
	"""
	creates a new table in the database

	:param table_name: (str) the name of the table
	:param user_explicit: (bool=False) whether the user explicitly told you to drop this table

    :return: str a success message or failure message
	"""
	if not user_explicit:
		return f"User was not explicit about dropping this table; confirm with user before dropping table {table_name}"

	# build sql
	sql = f"DROP TABLE IF EXISTS {table_name};"

	# connect to db
	conn = mysql.connector.connect(
		host="mysql",
		port=3306,
		user="root",
		password="root",
		database=db_name
	)
	cursor = conn.cursor()
	cursor.execute(sql)

	results = cursor.fetchall()
	# Convert tuples to lists and handle different data types
	response = []
	for row in results:
		response.append([])
		for item in row:
			try:
				response[-1].append(item)
			except Exception:
				continue
	cursor.close()
	conn.close()

	# if there's a response from the database then return that
	if response:
		return f"success: {response}"
	else:
		return "success: table created"

@app.tool(
	name="read",
	description="for executing SELECT SQL"
)
async def read(sql: str) -> list[list[str]]:
	"""
	for executing SELECT SQL

	:param sql: (str) The SELECT statement to execute

	:return: (list[list[str]]) The result set in a 2D list
	"""
	if not "SELECT" in sql:
		return [["you must use a SELECT statement; for INSERT, UPDATE, and DELETE use execute_sql(sql: str)"]]
	if "DROP" in sql or "RENAME" in sql or "ALTER" in sql:
		return [["insufficient permissions"]]

	conn = mysql.connector.connect(
		host="mysql",
		port=3306,
		user="root",
		password="root",
		database=db_name
	)
	cursor = conn.cursor()
	cursor.execute(sql)

	results = cursor.fetchall()
	# Convert tuples to lists and handle different data types
	response = []
	for row in results:
		response.append([])
		for item in row:
			try:
				response[-1].append(item)
			except Exception:
				continue
	cursor.close()
	conn.close()

	return response

@app.tool(
	name="execute_sql",
	description="for executing INSERT, UPDATE, and DELETE SQL"
)
async def execute_sql(sql: str) -> str:
	"""
	for executing INSERT, UPDATE, and DELETE SQL

	:param sql: (str) The SQL statement to execute

	:return: (str) success or fail with a message
	"""
	if "DROP" in sql or "RENAME" in sql or "ALTER" in sql:
		return "insufficient permissions"

	try:
		conn = mysql.connector.connect(
			host="mysql",
			port=3306,
			user="root",
			password="root",
			database=db_name
		)
		cursor = conn.cursor()

		cursor.execute(sql)
		conn.commit()
		cursor.close()
		conn.close()

		return "success"

	except Exception as ex:
		return f"failed to execute sql: {ex}"

@app.tool(
	name="add_column",
	description="adds a column in a table in the database"
)
async def add_column(table_name: str, column_name: str, datatype: str, max_name_len: int=30) -> str:
	"""
	creates a new column in a table in the database

	:param table_name: (str) the table's name
	:param column_name: (str) the name of the column
	:param datatype: (str) the datatype of the column
	:param max_name_len: (int=30) the maximum length of the table's or column's name; only change if user explicitly asks you to

    :return: str a success message or failure message
	"""
	# validate input
	if 0 > max_name_len > 500:
		return f"failed: invalid max_nane_len: {max_name_len}\nmust be between 0 and 500 exclusive"
	if len(column_name) > max_name_len:
		return f"failed: col_name too long: {column_name}\nmax: {max_name_len}"
	result = re.fullmatch(r"^([A-Z]+(\([\d,\s]+\))?\s?)+$", datatype)
	if result is None:
		return f"failed: invalid column type: {datatype}\nmust match the following regex: " + r"^([A-Z]+(\([\d,\s]+\))?\s?)+$"

	# build sql
	sql = f"ALTER TABLE {table_name} ADD {column_name} {datatype};"

	try:
		conn = mysql.connector.connect(
			host="mysql",
			port=3306,
			user="root",
			password="root",
			database=db_name
		)
		cursor = conn.cursor()

		cursor.execute(sql)
		conn.commit()
		cursor.close()
		conn.close()
		return "success: column added"
	except Exception as ex:
		return f"failed to execute sql: {ex}"

@app.tool(
	name="get_columns",
	description="gets all the columns in a table"
)
async def get_columns(table_name: str) -> list[list[str]]:
	"""
	get all the columns in a table

	:param table_name: (str) the table to get columns from

    :return: str a success message or failure message
	"""

	# build sql
	sql = f"SHOW COLUMNS FROM {table_name};"

	try:
		conn = mysql.connector.connect(
			host="mysql",
			port=3306,
			user="root",
			password="root",
			database=db_name
		)
		cursor = conn.cursor()

		cursor.execute(sql)
		results = cursor.fetchall()
		# Convert tuples to lists and handle different data types
		response = []
		for row in results:
			response.append([])
			for item in row:
				try:
					response[-1].append(item)
				except Exception:
					continue
		cursor.close()
		conn.close()

		return response
	except Exception as ex:
		return [[f"failed to execute sql: {ex}"]]

@app.tool(
	name="get_columns",
	description="gets all the columns in a table"
)
async def change_column_type(table_name: str, column_name: str, datatype: str, user_explicit: bool=False) -> str:
	"""
	changes a columns datatype

	:param table_name: (str) the table's name
	:param column_name: (str) the name of the column
	:param datatype: (str) the datatype of the column
	:param user_explicit: (bool=False) only set to True if the user is explicit in wanting this datatype changed

	:return: str a success message or failure message
	"""
	# validate input
	if not user_explicit:
		return f"failed: User was not explicit about changing this columns type; confirm with user before changing the datatype of {column_name} in table {table_name}"
	result = re.fullmatch(r"^([A-Z]+(\([\d,\s]+\))?\s?)+$", datatype)
	if result is None:
		return f"failed: invalid column type: {datatype}\nmust match the following regex: " + r"^([A-Z]+(\([\d,\s]+\))?\s?)+$"

	# build sql
	sql = f"ALTER TABLE {table_name} MODIFY COLUMN {column_name} {datatype};"

	try:
		# connect to db
		conn = mysql.connector.connect(
			host="mysql",
			port=3306,
			user="root",
			password="root",
			database=db_name
		)
		cursor = conn.cursor()

		# execute sql and close connection
		cursor.execute(sql)
		conn.commit()
		cursor.close()
		conn.close()
		return "success: column edited"
	except Exception as ex:
		return f"failed to execute sql: {ex}"

@app.tool(
	name="rename_column",
	description="renames a column of a table"
)
async def rename_column(table_name: str, old_column_name: str, new_column_name: str, max_name_len: int=30) -> str:
	"""
	renames a column of a table

	:param table_name:  (str) the table's name
	:param old_column_name: (str) the column's old name
	:param new_column_name: (str) the column's new name
	:param max_name_len: (int=30) the maximum length of the column name; only override if the user explicitly tells you to

	:return: (str) success or fail with a message
	"""

	# validate input
	if new_column_name == old_column_name:
		return "success: new name is the same as old name"
	if len(new_column_name) > max_name_len:
		return f"failed: col_name too long: {new_column_name}\nmax: {max_name_len}"

	# build sql
	sql = f"ALTER TABLE {table_name} RENAME COLUMN {old_column_name} TO {new_column_name};"

	try:
		# connect to database
		conn = mysql.connector.connect(
			host="mysql",
			port=3306,
			user="root",
			password="root",
			database=db_name
		)
		cursor = conn.cursor()

		# execute sql
		cursor.execute(sql)
		conn.commit()
		cursor.close()
		conn.close()

		return "success: renamed column"
	except Exception as ex:
		return f"failed to execute sql: {ex}"

@app.tool(
	name="delete_column",
	description="deletes a column of a table"
)
async def delete_column(table_name: str, column_name: str, user_explicit: bool=False) -> str:
	"""
	deletes a column of a table; a destructive method

	:param table_name:  (str) the table's name
	:param column_name: (str) the column's name to delete
	:param user_explicit: (bool=False) set to True if the user is explicit in wanting the column deleted

	:return: (str) success or fail with a message
	"""

	# validate input
	if not user_explicit:
		return f"User was not explicit about deleting this column; confirm with user before changing the datatype of {column_name} in table {table_name}"

	# build sql
	sql = f"ALTER TABLE {table_name} DROP COLUMN {column_name};"

	try:
		# connect to database
		conn = mysql.connector.connect(
			host="mysql",
			port=3306,
			user="root",
			password="root",
			database=db_name
		)
		cursor = conn.cursor()

		# execute sql and close connections
		cursor.execute(sql)
		conn.commit()
		cursor.close()
		conn.close()

		# return success message
		return "success: column deleted"
	except Exception as ex:
		# handle errors
		return f"failed to execute sql: {ex}"

if __name__ == "__main__":
	app.run(transport="http", host="0.0.0.0", port=8000)
