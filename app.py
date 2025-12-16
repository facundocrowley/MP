from flask import Flask, request, render_template, jsonify
from flask import session, redirect, url_for
from flask_session import Session
import time
import requests
import pyodbc
import re


app = Flask(__name__)
app = Flask(__name__)
app.secret_key = '123'
app.config['SESSION_TYPE'] = 'filesystem'  # Guardar sesiones en el sistema de archivos
Session(app)
#Destruye la sesion
app.config['SESSION_PERMANENT'] = False  # Hacer que las sesiones no sean permanentes
app.config['SESSION_COOKIE_NAME'] = 'tecnolar_session'  # Nombre de la cookie (opcional)
app.config['SESSION_COOKIE_HTTPONLY'] = True  # Solo accesible desde el servidor
app.config['SESSION_COOKIE_SECURE'] = False  # Requiere HTTPS (asegúrate de que tu entorno lo soporte)
#Olvida las credenciales
app.config['SESSION_TYPE'] = 'filesystem'  # Almacenamiento de sesiones en el sistema de archivos
app.config['SESSION_PERMANENT'] = False  # Sesión temporal
Session(app)



def leer_cfg():
    try:
        with open('config.cfg', 'r') as archivo:
            for line in archivo:
                line = line.strip()
                if line.startswith(";") or line.startswith("/"):
                    continue
                else:
                    opcion = re.split(r"\s*=\s*", line)  # Utilizar expresión regular para dividir en "=" con espacios opcionales
                    if len(opcion) == 2:
                        clave = opcion[0].strip()
                        valor = opcion[1].strip()
                        if clave == 'NombreServer':
                            NombreServer = valor
                            print('Archivo leido correctamente')
                        elif clave == 'NombreBase':
                            NombreBase = valor


        return NombreServer, NombreBase
    except IOError:
        print('Error al abrir el archivo')
#

def conexion():#Se crea la funcion para la conexion
    ConeError=1
    while ConeError==1:
        try:
            server,base=leer_cfg() #Trae los valores de la función en forma de lista y los guarda en las variables que corresponder
        except:
            print('Error al traer las variables de conexión')
        user='shs'
        Pass=''
        TiempoEspera='120'
        #Try para la conexión
        print('Intentando conectar a la base de datos...')
        try:
            conexion= pyodbc.connect('DRIVER={SQL server};SERVER='+server+';DATABASE='+base+';UID='+user+';PWD='+Pass+';Timeout='+TiempoEspera+';Encrypt=yes;TrustServerCertificate=yes;')
            print('Conexion exitosa')
            cursor=conexion.cursor()
            ConeError=0

            return  cursor
        except IOError as e:
            print('Error al conectar a la base')
            
            ConeError=1



def crear_sucursal_mp(ClienteWeb, NumeroSucursal, store_name, cliente_id, street_name, street_number, city_name, state_name, latitude, longitude):
    print(f"[crear_sucursal_mp] → INICIO para sucursal {NumeroSucursal}, cliente_id: {cliente_id}")
    cursor = conexion()
    try:
        # Buscar AccessToken
        query = f"SELECT TOP 1 AccessToken FROM ClientesMP WHERE ClienteWeb = ? AND ClienteID = ?"
        print(f"[crear_sucursal_mp] Ejecutando query: {query}")
        cursor.execute(query, (ClienteWeb, cliente_id))
        registros = cursor.fetchone()

        if not registros:
            print("[crear_sucursal_mp] No se encontró AccessToken")
            return {"message": "No se encontró el AccessToken para los datos proporcionados."}, 400

        access_token = registros[0]
        print(f"[crear_sucursal_mp] AccessToken obtenido: {access_token[:6]}...")

        # Obtener el user_id
        headers = {"Authorization": f"Bearer {access_token}"}
        user_data_url = "https://api.mercadopago.com/users/me"
        user_data_response = requests.get(user_data_url, headers=headers)
        user_data_json = user_data_response.json()

        if user_data_response.status_code != 200:
            print(f"[crear_sucursal_mp] Error al obtener user_id: {user_data_json}")
            return user_data_json, user_data_response.status_code

        user_id = user_data_json["id"]
        print(f"[crear_sucursal_mp] user_id obtenido: {user_id}")

        # Crear sucursal
        url = f"https://api.mercadopago.com/users/{user_id}/stores"
        payload = {
            "name": store_name,
            "external_id": NumeroSucursal,
            "location": {
                "latitude": float(latitude),
                "longitude": float(longitude),
                "street_number": str(street_number),
                "street_name": str(street_name),
                "city_name": str(city_name),
                "state_name": str(state_name)
            }
        }

        print(f"[crear_sucursal_mp] Enviando POST a {url} con payload: {payload}")
        response = requests.post(url, json=payload, headers=headers)
        data = response.json()
        print(f"[crear_sucursal_mp] Respuesta: {data}, status: {response.status_code}")
        return data, response.status_code

    except Exception as e:
        print(f"[crear_sucursal_mp] EXCEPCIÓN: {str(e)}")
        return {"message": f"Error interno: {str(e)}"}, 500
    finally:
        if cursor:
            cursor.close()

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # Obtener datos del formulario
        username = request.form.get('username')
        password = request.form.get('password')
        cliente_web = request.form.get('cliente_web')

        if not username or not password or not cliente_web:
            return render_template('login.html', message="Todos los campos son requeridos.")

        # Verificar credenciales contra la base de datos
        cursor = conexion()
        try:
            query = """
            SELECT Codigo,Usuario, Clave 
            FROM TecnolarWeb.dbo.Usuarios 
            WHERE Usuario = ? AND Clave = ?
            """
            cursor.execute(query, (username, password))
            user = cursor.fetchone()

            if user:
                # Guardar datos en la sesión
                session['codigo'] =user[0]
                session['username'] = username
                session['cliente_web'] = cliente_web
                # Obtener el nombre del cliente
                cursor2 = conexion()
                cursor2.execute("SELECT Nombre FROM TecnolarWeb.dbo.Clientes WHERE Codigo = ?", (cliente_web,))
                row = cursor2.fetchone()
                session['cliente_nombre'] = row[0] if row else f"Cliente {cliente_web}"
                cursor2.close()

                return redirect(url_for('dashboard'))  # Redirigir al panel principal tras login exitoso
            else:
                return render_template('login.html', message="Usuario o contraseña incorrectos.")
        except Exception as e:
            return render_template('login.html', message=f"Error al procesar la solicitud: {str(e)}")
        finally:
            if cursor:
                cursor.close()
    else:
        return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()  # Limpiar todos los datos de la sesión
    return redirect(url_for('login'))  # Redirigir al login




@app.route('/get-clientes-table', methods=['GET'])
def get_clientes_table():
    """
    Devuelve los clientes agrupados para mostrar en una tabla dinámica.
    """
    cursor = conexion()
    try:
        query = """
        SELECT 
            c.Codigo, 
            c.Nombre, 
            c.RazonSocial
        FROM 
            TecnolarWeb.dbo.Clientes c
        LEFT JOIN 
            TecnolarWeb.dbo.ClientesContactos cc ON cc.Cliente = c.Codigo
        LEFT JOIN 
            TecnolarWeb.dbo.ClientesSucursales cs ON cs.Cliente = c.Codigo
            
        GROUP BY 
            c.Codigo, c.Nombre, c.RazonSocial
        """
        cursor.execute(query)
        registros = cursor.fetchall()

        clientes = [
            {
                "Codigo": row[0],
                "Nombre": row[1],
                "RazonSocial": row[2]
            }
            for row in registros
        ]
        return jsonify(clientes)
    except Exception as e:
        return jsonify({"message": f"Error al obtener clientes: {str(e)}"}), 500
    finally:
        if cursor:
            cursor.close()



@app.route('/generate-tokens', methods=['POST','GET'])
def generate_tokens():
    print("[INICIO] Ejecutando generate_tokens")
    client_web = session['cliente_web']
    tg = request.form.get('TG')
    sucursales = request.form.get('Sucursales')
    street_name = request.form.get('street_name')
    street_number = request.form.get('street_number')
    city_name = request.form.get('city_name')
    state_name = request.form.get('state_name')
    latitude = request.form.get('latitude')
    longitude = request.form.get('longitude')
    token_log = []

    if not all([client_web, tg, sucursales, street_name, street_number, city_name, state_name, latitude, longitude]):
        print("[ERROR] Faltan datos en el formulario")
        return render_template(
            'generate_tokens.html',
            generate_token_message="Todos los campos son requeridos incluyendo dirección y coordenadas.",
            generate_token_message_type="error"
        )

    print("[INFO] Enviando solicitud de token a MercadoPago")
    url = "https://api.mercadopago.com/oauth/token"
    payload = {
        "grant_type": "authorization_code",
        "client_id": 4537892761365458,
        "client_secret": "CfALPOGgXygXjc1EJCbZPCIkwAWU3t8d",
        "code": tg,
        "redirect_uri": f"https://www.tecnolar.com.ar/"
    }

    response = requests.post(url, data=payload)
    response_json = response.json()

    if response.status_code != 200:
        print(f"[ERROR] Respuesta MercadoPago: {response_json}")
        return render_template(
            'generate_tokens.html',
            generate_token_message=f"Error al generar tokens: {response_json.get('error_description', 'Error desconocido')}",
            generate_token_message_type="error"
        )

    access_token = response_json.get("access_token")
    refresh_token = response_json.get("refresh_token")
    client_id = response_json.get("user_id")
    sucursales_lista = sucursales.split(',')

    print(f"[INFO] Token recibido. Cliente ID: {client_id}. Procesando sucursales: {sucursales_lista}")

    cursor = conexion()
    conn = cursor.connection
    try:
        for sucursal in sucursales_lista:
            sucursal = sucursal.strip()
            if not sucursal.isdigit():
                continue
            nombre_sucursal = f"Sucursal{sucursal}"

            print(f"[DB] Insertando sucursal {sucursal} en base de datos")
            query = f"""
                INSERT INTO ClientesMP (ClienteWeb, Sucursal, ClienteID, AccessToken, TG, FechaCreacion, Usuario)
                VALUES ({client_web}, {sucursal}, {client_id}, '{access_token}', '{refresh_token}', GETDATE(), {session['codigo']})
            """
            print(query)
            cursor.execute(query)

            print(f"[API] Llamando a crear_sucursal_directo_MP para sucursal {sucursal}")
            try:
                resultado, status = crear_sucursal_directo_MP(access_token, sucursal, nombre_sucursal)
                print(f"[API RESPUESTA] Resultado: {resultado}, status: {status}")

                if status == 201 and isinstance(resultado, dict) and 'id' in resultado:
                    token_log.append({
                        'sucursal': sucursal,
                        'estado': 'Creada',
                        'mensaje': f"ID MP: {resultado['id']}"
                    })
                else:
                    mensaje = resultado.get('message') if isinstance(resultado, dict) else str(resultado)
                    token_log.append({
                        'sucursal': sucursal,
                        'estado': 'Error',
                        'mensaje': mensaje
                    })

            except Exception as ex:
                print(f"[EXCEPCIÓN API] {str(ex)}")
                token_log.append({
                    'sucursal': sucursal,
                    'estado': 'Error',
                    'mensaje': f"Excepción: {str(ex)}"
                })

        print("[COMMIT] Confirmando cambios en base de datos")
        conn.commit()

    except Exception as e:
        print(f"[ERROR DB] {str(e)}. Realizando rollback...")
        conn.rollback()
        return render_template(
            'generate_tokens.html',
            generate_token_message=f"Error al guardar los registros: {str(e)}",
            generate_token_message_type="error",
            token_log=token_log
        )
    finally:
        print("[CLOSE] Cerrando cursor y conexión")
        if cursor:
            cursor.close()
        conn.close()

    print("[FIN] Renderizando resultados")
    return render_template(
        'generate_tokens.html',
        generate_token_message="Tokens generados y sucursales procesadas.",
        generate_token_message_type="success",
        token_log=token_log
    )





@app.route('/get-clientes', methods=['GET'])
def get_clientes():
    cursor = conexion()
    try:
        query = f"""
        SELECT 
    ClienteWeb,
    (
        SELECT STRING_AGG(Sucursal, ',')
        FROM (
            SELECT DISTINCT Sucursal
            FROM ClientesMP AS sub
            WHERE sub.ClienteWeb = main.ClienteWeb AND sub.ClienteID = main.ClienteID
        ) AS subquery
    ) AS Sucursal,
    ClienteID
FROM 
    ClientesMP AS main  where clienteweb = {session['cliente_web']}
GROUP BY 
    ClienteWeb, ClienteID;
"""
        cursor.execute(query)
        registros = cursor.fetchall()

        clientes = [
            {"ClienteWeb": row[0], "Sucursal": row[1], "ClienteID": row[2]}
            for row in registros
        ]
        return jsonify(clientes)
        print(jsonify(clientes))
    except Exception as e:
        return jsonify({"message": f"Error al obtener clientes: {str(e)}"}), 500
    finally:
        if cursor:
            cursor.close()
@app.route('/replicar-sucursal', methods=['POST'])
def replicar_sucursal():
    """
    Replica una sucursal en la base de datos y Mercado Pago.
    """
    data = request.json
    cliente_web = session['cliente_web']
    cliente_id = data.get('clienteID')
    numero_sucursal = data.get('numeroSucursal')
    nombre_sucursal = data.get('nombreSucursal')
    street_name = data.get('streetName')
    street_number = data.get('streetNumber')
    city_name = data.get('cityName')
    state_name = data.get('stateName')
    latitude = data.get('latitude')
    longitude = data.get('longitude')

    if not all([cliente_web, cliente_id, numero_sucursal, nombre_sucursal, street_name, street_number, city_name, state_name, latitude, longitude]):
        return jsonify({"message": "Faltan datos requeridos para crear la sucursal"}), 400


    cursor = conexion()
    try:
        query = f"""
            INSERT INTO ClientesMP (ClienteWeb, ClienteID, Sucursal, AccessToken, TG, FechaCreacion,usuario)
            SELECT TOP 1 ClienteWeb, ClienteID, '{numero_sucursal}', AccessToken, TG, GETDATE(),{session['codigo']}
            FROM ClientesMP WHERE ClienteWeb = {cliente_web} AND ClienteID = {cliente_id}
        """
        cursor.execute(query)
        cursor.commit()

        crear_sucursal_mp(cliente_web, numero_sucursal, nombre_sucursal, cliente_id, street_name, street_number, city_name, state_name, latitude, longitude)
        return jsonify({"message": "Sucursal replicada exitosamente."})
    except Exception as e:
        return jsonify({"message": f"Error al replicar sucursal: {str(e)}"}), 500
    finally:
        if cursor:
            cursor.close()


@app.route('/create-store', methods=['POST'])
def create_store():
    try:
        client_web = session.get('cliente_web')
        if not client_web:
            return render_template('create_store.html', create_store_message="Sesión expirada. Vuelva a ingresar.", create_store_message_type="error", clientes=[])

        store_name = request.form.get('store_name')
        external_id = request.form.get('external_id')
        cliente_id = request.form.get('cliente_id')
        street_name = request.form.get('street_name')
        street_number = request.form.get('street_number')
        city_name = request.form.get('city_name')
        state_name = request.form.get('state_name')
        latitude = request.form.get('latitude')
        longitude = request.form.get('longitude')

        # Obtener todos los ClienteID disponibles para este cliente_web
        cursor = conexion()
        cursor.execute("""
            SELECT DISTINCT ClienteID FROM ClientesMP 
            WHERE ClienteWeb = ?
            ORDER BY ClienteID
        """, (client_web,))
        registros = cursor.fetchall()
        clientes = [{"ClienteID": row[0]} for row in registros]

        if not store_name or not external_id or not cliente_id:
            if cursor:
                cursor.close()
            return render_template('create_store.html', create_store_message="Todos los campos son requeridos.", create_store_message_type="error", clientes=clientes)

        print(f"[CREATE STORE] Obteniendo token para cliente {client_web} y cuenta {cliente_id}")
        query = f"""
            SELECT TOP 1 AccessToken, TG, ClienteID
            FROM ClientesMP 
            WHERE ClienteWeb = {client_web} AND ClienteID = {cliente_id}
            ORDER BY FechaCreacion DESC
        """
        cursor.execute(query)
        row = cursor.fetchone()

        if not row:
            if cursor:
                cursor.close()
            return render_template('create_store.html', create_store_message="No se encontró un AccessToken válido para esta cuenta.", create_store_message_type="error", clientes=clientes)

        access_token, tg, cliente_id = row
        print(f"[CREATE STORE] AccessToken recuperado: {access_token[:6]}...")

        # Obtener el user_id
        user_data_url = f"https://api.mercadopago.com/users/me?access_token={access_token}"
        user_response = requests.get(user_data_url)
        user_json = user_response.json()

        if user_response.status_code != 200:
            if cursor:
                cursor.close()
            return render_template('create_store.html', create_store_message=f"Error al obtener user_id: {user_json.get('message', 'Desconocido')}", create_store_message_type="error", clientes=clientes)

        user_id = user_json.get("id")
        print(f"[CREATE STORE] user_id obtenido: {user_id}")

        # Crear sucursal
        url = f"https://api.mercadopago.com/users/{user_id}/stores?access_token={access_token}"
        payload = {
            "name": store_name,
            "external_id": external_id,
            "location": {
                "latitude": float(latitude),
                "longitude": float(longitude),
                "street_number": street_number,
                "street_name": street_name,
                "city_name": city_name,
                "state_name": state_name
            }
        }
        print(f"[CREATE STORE] Enviando POST a {url}")
        response = requests.post(url, json=payload)
        result = response.json()

        # Insertar en ClientesMP si no existe ya
        check_query = f"SELECT 1 FROM ClientesMP WHERE ClienteWeb = ? AND Sucursal = ?"
        cursor.execute(check_query, (client_web, external_id))
        exists = cursor.fetchone()

        if not exists:
            insert_query = f"""
                INSERT INTO ClientesMP (ClienteWeb, Sucursal, ClienteID, AccessToken, TG, FechaCreacion, Usuario)
                VALUES (?, ?, ?, ?, ?, GETDATE(), ?)
            """
            cursor.execute(insert_query, (client_web, external_id, cliente_id, access_token, tg, session['codigo']))
            cursor.commit()

        if cursor:
            cursor.close()

        if response.status_code == 201:
            return render_template('create_store.html', create_store_message="Sucursal creada correctamente.", create_store_message_type="success", clientes=clientes)
        else:
            mensaje = result.get('message', 'Error desconocido')
            return render_template('create_store.html', create_store_message=f"Error al crear la sucursal: {mensaje}", create_store_message_type="error", clientes=clientes)

    except Exception as e:
        print(f"[CREATE STORE] EXCEPCIÓN: {str(e)}")
        return render_template('create_store.html', create_store_message=f"Error al procesar la solicitud: {str(e)}", create_store_message_type="error", clientes=[])


# Ruta: Ver dispositivos Point
@app.route('/listar-point', methods=['GET'])
def listar_point():
    try:
        cliente_web = session.get('cliente_web')
        if not cliente_web:
            return render_template("list_point_devices.html", devices=[], message="Sesión expirada.", message_type="danger")

        # Obtener AccessTokens únicos por ClienteID (más reciente)
        cursor = conexion()
        cursor.execute("""
            SELECT mp.AccessToken, mp.ClienteID
            FROM ClientesMP mp
            INNER JOIN (
                SELECT ClienteID, MAX(FechaCreacion) AS UltimaFecha
                FROM ClientesMP
                WHERE ClienteWeb = ?
                GROUP BY ClienteID
            ) AS ultimos
            ON mp.ClienteID = ultimos.ClienteID AND mp.FechaCreacion = ultimos.UltimaFecha
        """, (cliente_web,))
        rows = cursor.fetchall()
        if cursor:
            cursor.close()

        if not rows:
            return render_template("list_point_devices.html", devices=[], message="No se encontraron cuentas asociadas.", message_type="warning")

        all_devices = []
        #print(f"[DEBUG] Respuesta dispositivos: {resp.json()}")

        for access_token, cliente_id in rows:
            headers = {"Authorization": f"Bearer {access_token}"}
            url = "https://api.mercadopago.com/point/integration-api/devices"
            response = requests.get(url, headers=headers)

            if response.status_code == 200:
                respuesta_json = response.json()
                dispositivos = respuesta_json.get("devices", [])

                if dispositivos:
                    for d in dispositivos:
                        if isinstance(d, dict):
                            d["cliente_id"] = cliente_id
                    all_devices.extend(dispositivos)
                else:
                    print(f"[ERROR] No se encontraron dispositivos para ClienteID {cliente_id}: {respuesta_json}")


                #dispositivos = resp.json()
                if isinstance(dispositivos, list):
                    for d in dispositivos:
                        if isinstance(d, dict):
                            d["cliente_id"] = cliente_id
                    all_devices.extend(dispositivos)
                else:
                    print("[ERROR] Respuesta inesperada (no es una lista):", dispositivos)

            else:
                print(f"[ERROR] Al obtener devices para ClienteID {cliente_id}: {response.text}")

        # Eliminar duplicados por ID de dispositivo
        devices_unicos = {d['id']: d for d in all_devices}.values()

        return render_template("list_point_devices.html", devices=devices_unicos, message=None, message_type=None)


    except Exception as e:
        print(f"[EXCEPCIÓN] listar_point: {str(e)}")
        return render_template("list_point_devices.html", devices=[], message="Error inesperado al listar dispositivos.", message_type="danger")


# Ruta: Activar modo PDV
@app.route('/activar-pdv', methods=['POST'])
def activar_pdv():
    try:
        device_id = request.form.get('device_id')
        cliente_id = request.form.get('cliente_id')
        cliente_web = session.get('cliente_web')

        if not device_id or not cliente_web:
            return redirect(url_for('listar_point'))

        # Buscar el AccessToken válido más reciente para este cliente
        cursor = conexion()
        cursor.execute("""
            SELECT TOP 1 AccessToken
            FROM ClientesMP
            WHERE ClienteWeb = ? AND ClienteID = ?
            ORDER BY FechaCreacion DESC
        """, (cliente_web,))
        row = cursor.fetchone()
        if cursor:
            cursor.close()

        if not row:
            return render_template("list_point_devices.html", devices=[], message="No se encontró token para activar el dispositivo.", message_type="danger")

        access_token = row[0]
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        url = f"https://api.mercadopago.com/point/integration-api/devices/{device_id}"
        payload = {"operating_mode": "PDV"}

        response = requests.patch(url, headers=headers, json=payload)

        if response.status_code == 200:
            message = "Modo PDV activado correctamente."
            message_type = "success"
        else:
            try:
                error_data = response.json()
                mensaje = error_data.get("message", response.text)
            except Exception as ex:
                mensaje = str(ex)

            message = f"No se pudo activar el modo PDV: {mensaje}"
            message_type = "danger"
            print(f"[ERROR] Activar PDV: {message}")


        # Recargar lista actualizada de dispositivos
        cursor = conexion()
        cursor.execute("""
            SELECT mp.AccessToken, mp.ClienteID
            FROM ClientesMP mp
            INNER JOIN (
                SELECT ClienteID, MAX(FechaCreacion) AS UltimaFecha
                FROM ClientesMP
                WHERE ClienteWeb = ?
                GROUP BY ClienteID
            ) AS ultimos
            ON mp.ClienteID = ultimos.ClienteID AND mp.FechaCreacion = ultimos.UltimaFecha
        """, (cliente_web,))
        rows = cursor.fetchall()
        if cursor:
            cursor.close()

        devices = []
        for access_token, cliente_id in rows:
            headers = {"Authorization": f"Bearer {access_token}"}
            url = "https://api.mercadopago.com/point/integration-api/devices"
            resp = requests.get(url, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                dispositivos = data.get("devices", [])
                for d in dispositivos:
                    if isinstance(d, dict):
                        d["cliente_id"] = cliente_id
                devices.extend(dispositivos)


        return render_template("list_point_devices.html", devices=devices, message=message, message_type=message_type)


    except Exception as e:
        print(f"[EXCEPCIÓN] activar_pdv: {str(e)}")
        return render_template("list_point_devices.html", devices=[], message=f"Error interno: {str(e)}", message_type="danger")


@app.route('/enlistar-sucursales', methods=['GET'])
def enlistarSucursales():
    try:
        print("[ENLISTAR] Iniciando proceso de listado de sucursales")
        client_web = session.get('cliente_web')
        print(f"[ENLISTAR] Cliente web desde sesión: {client_web}")

        if not client_web:
            print("[ENLISTAR] No hay cliente en sesión")
            return render_template('enlistar_sucursales.html', sucursales=[], error="Sesión expirada. Vuelva a ingresar.")

        cursor = conexion()
        query = """
            SELECT mp.AccessToken, mp.ClienteID
            FROM ClientesMP mp
            INNER JOIN (
                SELECT ClienteID, MAX(FechaCreacion) AS UltimaFecha
                FROM ClientesMP
                WHERE ClienteWeb = ?
                GROUP BY ClienteID
            ) AS ultimos
            ON mp.ClienteID = ultimos.ClienteID AND mp.FechaCreacion = ultimos.UltimaFecha
        """
        print(f"[ENLISTAR] Ejecutando query SQL: {query}")
        cursor.execute(query, (client_web,))
        rows = cursor.fetchall()
        if cursor:
            cursor.close()

        if not rows:
            print("[ENLISTAR] No se encontraron cuentas activas")
            return render_template('enlistar_sucursales.html', sucursales=[], error="No se encontraron cuentas de MP para este cliente.")

        sucursales = []

        for access_token, cliente_id in rows:
            headers = {"Authorization": f"Bearer {access_token}"}

            print(f"[ENLISTAR] Obteniendo user_id para ClienteID {cliente_id}")
            user_resp = requests.get("https://api.mercadopago.com/users/me", headers=headers)
            if user_resp.status_code != 200:
                print(f"[ENLISTAR] Error user_id para ClienteID {cliente_id}: {user_resp.text}")
                continue

            user_id = user_resp.json().get("id")
            if not user_id:
                print(f"[ENLISTAR] user_id vacío para ClienteID {cliente_id}")
                continue

            url = f"https://api.mercadopago.com/users/{user_id}/stores/search"
            print(f"[ENLISTAR] Consultando sucursales para user_id {user_id} → {url}")
            stores_response = requests.get(url, headers=headers)

            if stores_response.status_code != 200:
                print(f"[ENLISTAR] Fallo al consultar stores: {stores_response.text}")
                continue

            data = stores_response.json()
            sucursales_encontradas = data.get("results", [])
            print(f"[ENLISTAR] Sucursales encontradas: {len(sucursales_encontradas)}")

            ids_existentes = {s['id'] for s in sucursales}  # IDs ya agregados

            for suc in sucursales_encontradas:
                if suc.get('id') not in ids_existentes:
                    suc['cliente_id'] = cliente_id  # Añadir el identificador
                    sucursales.append(suc)
                    ids_existentes.add(suc['id'])



        print(f"[ENLISTAR] Total acumulado de sucursales: {len(sucursales)}")
        return render_template('enlistar_sucursales.html', sucursales=sucursales)

    except Exception as e:
        print(f"[ENLISTAR] EXCEPCIÓN GENERAL: {str(e)}")
        return render_template('enlistar_sucursales.html', sucursales=[], error=f"Error inesperado: {str(e)}")



@app.route('/create-pos-auto', methods=['POST'])
def create_pos_auto():
    """
    Crea una caja (POS) automáticamente en Mercado Pago.
    """
    cliente_web = session['cliente_web']  # ClienteWeb
    sucursal = request.form.get('sucursal')  # Número de sucursal
    numero_caja = request.form.get('numero_caja')  # Número de caja

    # Validar campos requeridos
    if not cliente_web or not sucursal or not numero_caja:
        return jsonify({
            "message": "Todos los campos son requeridos (ClienteWeb, Sucursal, Número de Caja).",
            "status_code": 400
        }), 400

    try:
        
        # Obtener AccessToken más reciente según cliente_web y sucursal
        cursor = conexion()
        query = """
            SELECT TOP 1 AccessToken
            FROM ClientesMP
            WHERE ClienteWeb = ? AND Sucursal = ?
            ORDER BY FechaCreacion DESC
        """
        cursor.execute(query, (cliente_web, sucursal))
        result = cursor.fetchone()


        if not result:
            return render_template("create_pos.html",
            create_pos_message=f"No se encontró AccessToken para ClienteWeb {cliente_web}.",
            create_pos_message_type="error"
        )


        access_token = result[0]

        # Consultar el nombre de la sucursal en MercadoPago
        headers = {"Authorization": f"Bearer {access_token}"}
        user_data_url = "https://api.mercadopago.com/users/me"
        user_data_response = requests.get(user_data_url, headers=headers)

        if user_data_response.status_code != 200:
            return render_template("create_pos.html",
                create_pos_message=f"Error al obtener User ID: {user_data_response.text}",
                create_pos_message_type="error"
            )


        user_id = user_data_response.json().get("id")
        if not user_id:
            return render_template("create_pos.html",
                create_pos_message="No se pudo obtener el User ID.",
                create_pos_message_type="error"
            )


        # Buscar el store_id usando store_external_id
        store_search_url = f"https://api.mercadopago.com/users/{user_id}/stores/search?external_id={sucursal}"
        search_response = requests.get(store_search_url, headers=headers)

        if search_response.status_code != 200:
            try:
                error_json = search_response.json()
                mensaje_error = error_json.get("message", "Error desconocido.")
            except Exception as e:
                mensaje_error = search_response.text or str(e)

            return render_template("create_pos.html",
                create_pos_message=f"Error al buscar la sucursal: {mensaje_error}",
                create_pos_message_type="error"
            )

        results = search_response.json().get("results", [])
        if not results:
            return render_template("create_pos.html",
                create_pos_message=f"No se encontró sucursal con StoreExternalID={sucursal}.",
                create_pos_message_type="error"
            )


        store = results[0]
        store_id = store.get("id")
        store_name = store.get("name")

        if not store_id or not store_name:
            return render_template("create_pos.html",
                create_pos_message="Sucursal encontrada, pero falta información (ID o Nombre).",
                create_pos_message_type="error"
            )


        # Generar el nombre dinámico para la caja
        pos_name = f"{store_name}Caja{numero_caja}"

        # Generar el POS External ID según el formato

        pos_external_id = f"Emp{int(cliente_web):04}Suc{int(sucursal):04}Caj{int(numero_caja):04}"

        # Crear el POS
        create_pos_url = "https://api.mercadopago.com/pos"
        payload = {
            "name": pos_name,
            "fixed_amount": False,
            "store_id": store_id,
            "external_store_id": sucursal,
            "external_id": pos_external_id,
            "category": 621102
        }
        create_pos_response = requests.post(create_pos_url, headers=headers, json=payload)

        if create_pos_response.status_code != 201:
            return render_template("create_pos.html",
                create_pos_message=f"Error al crear la caja: {create_pos_response.text}",
                create_pos_message_type="error"
            )


        return render_template("create_pos.html",
            create_pos_message=f"Caja creada exitosamente: {pos_name} (ID externo: {pos_external_id})",
            create_pos_message_type="success"
        )

    except Exception as e:
        print(f"[CREATE POS ERROR] Excepción: {str(e)}")
        return render_template("create_pos.html",
            create_pos_message=f"Error inesperado: {str(e)}",
            create_pos_message_type="error"
        )



@app.route('/list-pos', methods=['POST'])
def list_pos():
    """
    Lista las cajas (POS) de una sucursal usando ClienteWeb y StoreExternalID.
    """
    cliente_web = session['cliente_web']  # ClienteWeb
    sucursal = request.form.get('sucursal')  # StoreExternalID

    # Validar campos requeridos
    if not cliente_web or not sucursal:
        return jsonify({
            "message": "Todos los campos son requeridos (ClienteWeb, Sucursal).",
            "status_code": 400
        }), 400

    try:
        # Obtener AccessToken desde la base de datos usando ClienteWeb
        cursor = conexion()
        query = """
            SELECT TOP 1 AccessToken
            FROM ClientesMP
            WHERE ClienteWeb = ? AND Sucursal = ?
            ORDER BY FechaCreacion DESC
        """
        cursor.execute(query, (cliente_web, sucursal))
        result = cursor.fetchone()


        if not result:
            return jsonify({"message": f"No se encontró AccessToken para ClienteWeb {cliente_web}.", "status_code": 404}), 404

        access_token = result[0]

        # Obtener User ID desde MercadoPago
        headers = {"Authorization": f"Bearer {access_token}"}
        user_data_url = "https://api.mercadopago.com/users/me"
        user_data_response = requests.get(user_data_url, headers=headers)

        if user_data_response.status_code != 200:
            return jsonify({
                "message": "Error al obtener User ID.",
                "status_code": user_data_response.status_code,
                "error": user_data_response.text
            }), user_data_response.status_code

        user_id = user_data_response.json().get("id")
        if not user_id:
            return jsonify({"message": "No se pudo obtener User ID.", "status_code": 500}), 500

        # Buscar Store ID usando StoreExternalID
        store_search_url = f"https://api.mercadopago.com/users/{user_id}/stores/search?external_id={sucursal}"
        search_response = requests.get(store_search_url, headers=headers)

        if search_response.status_code != 200:
            try:
                error_json = search_response.json()
                mensaje_error = error_json.get("message", "Error desconocido.")
            except Exception as e:
                mensaje_error = search_response.text or str(e)


            return render_template("create_pos.html",
                create_pos_message=f"Error al crear la caja: {mensaje_error}",
                create_pos_message_type="error"
            )

              

        results = search_response.json().get("results", [])
        if not results:
            return jsonify({"message": f"No se encontró sucursal con StoreExternalID={sucursal}.", "status_code": 404}), 404

        store_id = results[0].get("id")
        if not store_id:
            return jsonify({"message": "Sucursal encontrada, pero no tiene un Store ID válido.", "status_code": 500}), 500

        # Listar POS usando Store ID
        list_pos_url = f"https://api.mercadopago.com/pos?store_id={store_id}"
        list_response = requests.get(list_pos_url, headers=headers)

        if list_response.status_code != 200:
            return jsonify({
                "message": "Error al listar las cajas (POS).",
                "status_code": list_response.status_code,
                "error": list_response.text
            }), list_response.status_code

        # Procesar los datos de las cajas
        pos_data = list_response.json().get("results", [])
        pos_list = []

        for pos in pos_data:
            pos_name = pos.get("name")
            qr_image_url = pos.get("qr", {}).get("image")  # URL de la imagen del QR
            template_document = pos.get("qr", {}).get("template_document")  # URL del documento PDF para descargar
            pos_list.append({
                "name": pos_name,
                "qr_image_url": qr_image_url,
                "template_document": template_document  # Agregar este campo
            })

        # Renderizar resultados en la plantilla
        return render_template("list_pos.html", pos_list=pos_list, message=f"Cajas de la sucursal {sucursal} listadas correctamente.")


    except Exception as e:
        return jsonify({"message": f"Error al procesar la solicitud: {str(e)}", "status_code": 500}), 500
@app.route('/api/ObtenerToken', methods=['GET'])
def obtener_token():
    cliente_web = request.args.get('ClienteWeb')
    sucursal = request.args.get('Sucursal')

    if not cliente_web or not sucursal:
        return jsonify({
            "ClienteWeb": cliente_web,
            "Sucursal": sucursal,
            "Status": 400,
            "Message": "Faltan parámetros ClienteWeb o Sucursal",
            "Token": "",
            "TG": "",
            "FechaCreacion": ""
        }), 400

    try:
        cursor = conexion()
        # PRIMERA CONSULTA: Obtener el ClienteID para esa combinación
        query_cliente_id = """
        SELECT TOP 1 ClienteID 
        FROM ClientesMP 
        WHERE ClienteWeb = ? AND Sucursal = ?
        ORDER BY FechaCreacion DESC
        """
        cursor.execute(query_cliente_id, (cliente_web, sucursal))
        cliente_result = cursor.fetchone()
        
        if not cliente_result:
            return jsonify({
                "ClienteWeb": cliente_web,
                "Sucursal": sucursal,
                "Status": 404,
                "Message": "No se encontró ClienteID para los parámetros indicados",
                "Token": "",
                "TG": "",
                "FechaCreacion": ""
            }), 404
        
        cliente_id = cliente_result[0]
        
        # SEGUNDA CONSULTA: Buscar el token más reciente para ese ClienteID
        query = """
        SELECT TOP 1 AccessToken, TG, FechaCreacion 
        FROM ClientesMP 
        WHERE ClienteWeb = ? AND ClienteID = ?
        ORDER BY FechaCreacion DESC
        """
        cursor.execute(query, (cliente_web, cliente_id))
        result = cursor.fetchone()
        if result:
            access_token, tg, fecha = result
            fecha_str = fecha.strftime("%d/%m/%Y %H:%M:%S")
            return jsonify({
                "ClienteWeb": cliente_web,
                "Sucursal": sucursal,
                "Status": 200,
                "Message": "ok",
                "Token": access_token,
                "TG": tg,
                "FechaCreacion": fecha_str
            })
        else:
            return jsonify({
                "ClienteWeb": cliente_web,
                "Sucursal": sucursal,
                "Status": 404,
                "Message": "No se encontró token para los parámetros indicados",
                "Token": "",
                "TG": "",
                "FechaCreacion": ""
            }), 404
    except Exception as e:
        return jsonify({
            "ClienteWeb": cliente_web,
            "Sucursal": sucursal,
            "Status": 500,
            "Message": f"Error interno: {str(e)}",
            "Token": "",
            "TG": "",
            "FechaCreacion": ""
        }), 500
    finally:
        if cursor:
            cursor.close()
@app.route('/')
def dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/tokens', methods=['GET'])
def pantalla_generate_tokens():
    return render_template("generate_tokens.html")

@app.route('/crear-sucursal', methods=['GET'])
def pantalla_create_store():
    # Lista de ciudades válidas de MercadoPago (extraída de ModificarSucursal.py)
    MERCADOPAGO_VALID_CITIES = [
        "12 De Octubre", "25 de Mayo", "4 DE noviembre", "9 de Julio", "Adela", "Adolfo Alsina", 
        "Adolfo Gonzales Chaves", "Aeropuerto Ezeiza", "Aguara", "Aguas Verdes", "Alagon", "Alberti", 
        "Alegre", "Alejandro Korn", "Almirante Brown", "Alsina", "Alto Los Cardales", "Amalia", "Araujo", 
        "Arrecifes", "Arroyo Aleli", "Arroyo Pareja", "Arturo Segui", "Arturo Vatteone", "Atucha", 
        "Avellaneda", "Ayacucho", "Azul", "Bahía Blanca", "Balcarce", "Baradero", "Beccar", "Benito Juárez", 
        "Berazategui", "Berisso", "Beruti", "Blaquier", "Bolívar", "Boulogne", "Bragado", "Brandsen", 
        "Cabildo", "Calfucura", "Campana", "Capitán Sarmiento", "Cariló", "Carlos Casares", "Carlos Tejedor", 
        "Carmen de Areco", "Caseros", "Castelar", "Castelli", "Cañada La Rica", "Cañuelas", 
        "Chacabuco", "Chapadmalal", "Chascomús", "Chivilcoy", "Coliqueo", "Colman", "Colón", 
        "Coronel Dorrego", "Coronel Granada", "Coronel Pringles", "Coronel Rosales", "Coronel Suárez", 
        "Cuartel Iv", "Cucha Cucha", "Daireaux", "Del Viso", "Dolores", "Don Torcuato", "Dos Hermanos", 
        "El Durazno", "El Espinillo", "El Pino", "El Socorro", "El Trio", "Emilio Lamarca", "Ensenada", 
        "Escobar", "Espartillar", "Esteban Echeverría", "Exaltación de la Cruz", "Ezeiza", "Flamenco", 
        "Florencio Varela", "Florentino Ameghino", "General Alvarado", "General Alvear", "General Arenales", 
        "General Belgrano", "General Daniel Cerri", "General Guido", "General La Madrid", "General Las Heras", 
        "General Lavalle", "General Madariaga", "General Paz", "General Pinto", "General Pueyrredón", 
        "General Rodríguez", "General San Martín", "General Viamonte", "General Villegas", "Guaminí", 
        "Hipólito Yrigoyen", "Hurlingham", "Ituzaingó", "Jose Clemente Paz", "Junín", "La Matanza", 
        "La Plata", "Lanús", "Laprida", "Las Flores", "Las Toninas", "Leandro N. Alem", "Lincoln", 
        "Lobería", "Lobos", "Lomas de Zamora", "Los Cardales", "Luján", "Magdalena", "Maipú", 
        "Malvinas Argentinas", "Manuel Alberti", "Manuel B Gonnet", "Mar del Plata", "Mar del Sur", 
        "Mar del Tuyu", "Marcos Paz", "Mercedes", "Merlo", "Miramar", "Monte", "Monte Hermoso", 
        "Moreno", "Morón", "Navarro", "Necochea", "Olavarría", "Ostende", "Pergamino", "Pila", 
        "Pilar", "Pinamar", "Presidente Perón", "Quilmes", "Ramallo", "Ranchos", "Rauch", 
        "Rivadavia", "Rojas", "Roque Pérez", "Saavedra", "Saladillo", "Salliqueló", "Salto", 
        "San Andrés de Giles", "San Antonio de Areco", "San Bernardo Del Tuyu", "San Cayetano", 
        "San Clemente Del Tuyu", "San Fernando", "San Isidro", "San Miguel", "San Nicolás", 
        "San Pedro", "San Vicente", "Suipacha", "Tandil", "Tapalqué", "Tigre", "Tordillo", 
        "Tornquist", "Trenque Lauquen", "Tres Arroyos", "Tres Lomas", "Tres de febrero", 
        "Vicente López", "Villa Gesell", "Villarino", "Zárate"
    ]
    
    cursor = conexion()
    cursor.execute("""
        SELECT DISTINCT ClienteID FROM ClientesMP 
        WHERE ClienteWeb = ?
        ORDER BY ClienteID
    """, (session['cliente_web'],))
    registros = cursor.fetchall()
    if cursor:
        cursor.close()
    
    clientes = [{"ClienteID": row[0]} for row in registros]
    
    return render_template("create_store.html", 
                         clientes=clientes, 
                         valid_cities=MERCADOPAGO_VALID_CITIES)


@app.route('/replicar-sucursal', methods=['GET'])
def pantalla_replicar_sucursal():
    if 'username' not in session:
        return redirect(url_for('login'))

    cursor = conexion()
    try:
        query = """
        SELECT 
            ClienteWeb,
            (
                SELECT STRING_AGG(Sucursal, ',')
                FROM (
                    SELECT DISTINCT Sucursal
                    FROM ClientesMP AS sub
                    WHERE sub.ClienteWeb = main.ClienteWeb AND sub.ClienteID = main.ClienteID
                ) AS subquery
            ) AS Sucursal,
            ClienteID
        FROM 
            ClientesMP AS main
        WHERE 
            ClienteWeb = ?
        GROUP BY 
            ClienteWeb, ClienteID
        """
        cursor.execute(query, (session['cliente_web'],))
        registros = cursor.fetchall()

        clientes = [
            {"ClienteWeb": row[0], "Sucursal": row[1], "ClienteID": row[2]}
            for row in registros
        ]

        return render_template("replicar_sucursal.html", clientes=clientes)

    except Exception as e:
        return render_template("replicar_sucursal.html", clientes=[], message=str(e))
    finally:
        if cursor:
            cursor.close()


@app.route('/crear-pos', methods=['GET'])
def pantalla_create_pos():
    return render_template("create_pos.html")

@app.route('/listar-sucursales', methods=['GET'])
def pantalla_listar_sucursales():
    return enlistarSucursales()


@app.route('/listar-pos', methods=['GET'])
def pantalla_listar_pos():
    return render_template("list_pos.html", pos_list=[], message="")

def crear_sucursal_directo_MP(access_token, numero_sucursal, nombre_sucursal):
    print(f"[crear_sucursal_directo_MP] Creando sucursal {numero_sucursal} con token directo")

    try:
        # Obtener el user_id con el token dado
        user_data_url = f"https://api.mercadopago.com/users/me?access_token={access_token}"
        print(f"[crear_sucursal_directo_MP] GET {user_data_url}")
        user_data_response = requests.get(user_data_url)
        user_data_json = user_data_response.json()

        if user_data_response.status_code != 200:
            print(f"[crear_sucursal_directo_MP] Error al obtener user_id: {user_data_json}")
            return {"message": "Error al obtener user_id desde MP"}, 400

        user_id = user_data_json.get("id")
        print(f"[crear_sucursal_directo_MP] user_id obtenido: {user_id}")

        # Crear la sucursal
        url = f"https://api.mercadopago.com/users/{user_id}/stores?access_token={access_token}"
        payload = {
        "name": nombre_sucursal,
        "external_id": numero_sucursal,
        "location": {
            "latitude": float(latitude),
            "longitude": float(longitude),
            "street_number": str(street_number),
            "street_name": str(street_name),
            "city_name": str(city_name),
            "state_name": str(state_name)
        }
        }
        print(f"[crear_sucursal_directo_MP] POST {url} con payload: {payload}")
        response = requests.post(url, json=payload)
        data = response.json()
        print(f"[crear_sucursal_directo_MP] Resultado: {data}, status: {response.status_code}")
        return data, response.status_code

    except Exception as e:
        print(f"[crear_sucursal_directo_MP] EXCEPCIÓN: {str(e)}")
        return {"message": f"Error interno: {str(e)}"}, 500

@app.route('/api/RefrescarToken', methods=['POST'])
def refrescar_token():
    from datetime import datetime
    cursor = None
    data = request.get_json()
    cliente_web = data.get('ClienteWeb')
    sucursal = data.get('Sucursal')
    tg = data.get('TG')
    fecha_creacion = data.get('FechaCreacion')
    detalle = data.get('Detalle')

    if not all([cliente_web, sucursal, tg, fecha_creacion, detalle]):
        return jsonify({
            "Status": 400,
            "Message": "Faltan datos requeridos en el JSON"
        }), 400

    try:
        # Obtener nuevo access_token usando el refresh_token (TG)
        url = "https://api.mercadopago.com/oauth/token"
        payload = {
            "grant_type": "refresh_token",
            "client_id": 4537892761365458,
            "client_secret": "CfALPOGgXygXjc1EJCbZPCIkwAWU3t8d",
            "refresh_token": tg
        }
        response = requests.post(url, data=payload)
        response_json = response.json()

        if response.status_code != 200:
            return jsonify({
                "Status": 500,
                "Message": f"Error al refrescar token - Status: {response.status_code}, Error: {response_json.get('error_description', response_json)}"
            }), 500

        access_token = response_json.get("access_token")
        new_tg = response_json.get("refresh_token")
        cliente_id = response_json.get("user_id")

        if not all([access_token, new_tg, cliente_id]):
            return jsonify({
                "Status": 500,
                "Message": "La respuesta de MercadoPago es incompleta"
            }), 500

        cursor = conexion()

        # Obtener las sucursales que coincidan con ClienteWeb y ClienteID
        query_sucursales = """
            SELECT DISTINCT Sucursal,ClienteID
            FROM ClientesMP
            WHERE ClienteWeb = ? AND Sucursal = ? 
        """
        cursor.execute(query_sucursales, (cliente_web, sucursal))
        sucursales_result = cursor.fetchall()

        if not sucursales_result:
            return jsonify({
                "Status": 404,
                "Message": "No se encontraron sucursales para actualizar con ese ClienteWeb y ClienteID"
            }), 404

        # Fecha de creación actual
        now = datetime.now()
        fecha_formateada = now.strftime("%d/%m/%Y %H:%M:%S")

        # Insertar un nuevo registro por cada sucursal encontrada
        for row in sucursales_result:
            suc = row[0]
            ClienteID = row[1]
            print(row)
            
            insert_query = """
                INSERT INTO ClientesMP (ClienteWeb, Sucursal, ClienteID, AccessToken, TG, FechaCreacion, Usuario)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            cursor.execute(insert_query, (cliente_web, sucursal, ClienteID, access_token, new_tg, now, 9999))

        cursor.commit()

        return jsonify({
            "Status": 200,
            "Message": "Token refrescado e insertado correctamente",
            "Token": access_token,
            "TG": new_tg,
            "FechaCreacion": fecha_formateada
        })

    except Exception as e:
        return jsonify({
            "Status": 500,
            "Message": f"Error al procesar la solicitud: {str(e)}"
        }), 500
    finally:
        if cursor:
            cursor.close()

@app.route('/cambiar-modo', methods=['POST'])
def cambiar_modo_point():
    try:
        device_id = request.form.get('device_id')
        cliente_id = request.form.get('cliente_id') 
        nuevo_modo = request.form.get('nuevo_modo')
        cliente_web = session.get('cliente_web')

        if not device_id or not nuevo_modo or not cliente_web:
            return redirect(url_for('listar_point'))

        # Buscar el AccessToken correcto según el device_id
        cursor = conexion()
        cursor.execute("""
            SELECT TOP 1 mp.AccessToken
            FROM ClientesMP mp
            INNER JOIN (
                SELECT ClienteID, MAX(FechaCreacion) AS UltimaFecha
                FROM ClientesMP
                WHERE ClienteWeb = ? AND ClienteID = ?
                GROUP BY ClienteID
            ) ultimos
            ON mp.ClienteID = ultimos.ClienteID AND mp.FechaCreacion = ultimos.UltimaFecha
            WHERE mp.ClienteWeb = ? 
            ORDER BY mp.FechaCreacion DESC
        """, (cliente_web, cliente_id,cliente_web))

        row = cursor.fetchone()
        if cursor:
            cursor.close()

        if not row:
            return render_template("list_point_devices.html", devices=[], message="No se encontró token para cambiar el modo.", message_type="danger")

        access_token = row[0]
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }

        url = f"https://api.mercadopago.com/point/integration-api/devices/{device_id}"
        payload = {"operating_mode": nuevo_modo}
        response = requests.patch(url, headers=headers, json=payload)

        if response.status_code == 200:
            message = f"Modo cambiado a {nuevo_modo} correctamente."
            message_type = "success"
        else:
            try:
                mensaje = response.json().get("message", response.text)
            except:
                mensaje = response.text
            message = f"No se pudo cambiar el modo: {mensaje}"
            message_type = "danger"

        # Forzamos recarga de la página después de 3 segundos
        return f"""
            <script>
                setTimeout(function() {{
                    window.location.href = '/listar-point';
                }}, 3000);
            </script>
            
        """

    except Exception as e:
        print(f"[EXCEPCIÓN] cambiar_modo_point: {str(e)}")
        return render_template("list_point_devices.html", devices=[], message=f"Error interno: {str(e)}", message_type="danger")


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002, debug=True)
