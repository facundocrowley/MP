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
            conexion= pyodbc.connect('DRIVER={SQL server};SERVER='+server+';DATABASE='+base+';UID='+user+';PWD='+Pass+';Timeout='+TiempoEspera+';')
            print('Conexion exitosa')
            cursor=conexion.cursor()
            ConeError=0

            return  cursor
        except IOError:
            print('Error al conectar a la base')
            ConeError=1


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
                "latitude": -34.603722,
                "longitude": -58.381592,
                "street_number": "1234",
                "street_name": "Calle genérica",
                "city_name": "12 De Octubre",
                "state_name": "Buenos Aires"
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

def crear_sucursal_mp(ClienteWeb, NumeroSucursal, store_name, cliente_id):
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
                "latitude": -34.603722,
                "longitude": -58.381592,
                "street_number": "1234",
                "street_name": "Calle genérica",
                "city_name": "12 De Octubre",
                "state_name": "Buenos Aires"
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
                session['usuario'] = username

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
        cursor.close()



@app.route('/generate-tokens', methods=['GET', 'POST'])
def generate_tokens():
    if request.method == 'GET':
        return render_template('generate_tokens.html')

    print("[INICIO] Ejecutando generate_tokens")
    client_web = session['cliente_web']
    tg = request.form.get('TG')
    sucursales = request.form.get('Sucursales')
    token_log = []

    if not client_web or not tg or not sucursales:
        print("[ERROR] Faltan datos en el formulario")
        return render_template(
            'generate_tokens.html',
            generate_token_message="Todos los campos son requeridos (ClienteWeb, TG, Sucursales).",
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
        cursor.close()
@app.route('/replicar-sucursal', methods=['GET', 'POST'])
def replicar_sucursal():
    """
    Replica una sucursal en la base de datos y en Mercado Pago.
    """
    if request.method == 'GET':
        print('Hay un get así que redirecciona')
        return redirect('/')

    data = request.get_json()
    cliente_web = data.get('clienteWeb')
    cliente_id = data.get('clienteID')
    numero_sucursal = data.get('numeroSucursal')
    nombre_sucursal = data.get('nombreSucursal')

    if not cliente_web or not cliente_id or not numero_sucursal or not nombre_sucursal:
        return jsonify({"message": "Todos los campos son requeridos."}), 400

    try:
        # Insertar en la base de datos
        cursor = conexion()
        insert_query = f"""
            INSERT INTO ClientesMP (ClienteWeb, ClienteID, Sucursal, AccessToken, TG, FechaCreacion, Usuario)
            SELECT TOP 1 ClienteWeb, ClienteID, '{numero_sucursal}', AccessToken, TG, GETDATE(), {session['codigo']}
            FROM ClientesMP
            WHERE ClienteWeb = {cliente_web} AND ClienteID = {cliente_id}
        """
        print(f"[REPLICAR] Ejecutando INSERT:\n{insert_query}")
        cursor.execute(insert_query)
        cursor.commit()
        cursor.close()

        # Crear en Mercado Pago
        resultado, status = crear_sucursal_mp(cliente_web, numero_sucursal, nombre_sucursal, cliente_id)

        if status != 201:
            print(f"[REPLICAR] Error en Mercado Pago: {resultado}")
            return jsonify({"message": f"Error al replicar en MP: {resultado.get('message', 'desconocido')}"}), 400

        return jsonify({"message": "Sucursal replicada exitosamente."}), 200

    except Exception as e:
        print(f"[REPLICAR] Excepción inesperada: {str(e)}")
        return jsonify({"message": f"Error al replicar sucursal: {str(e)}"}), 500




@app.route('/listar-sucursales', methods=['GET'])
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

            for suc in sucursales_encontradas:
                suc['cliente_id'] = cliente_id  # Añadir el identificador
            sucursales.extend(sucursales_encontradas)


        print(f"[ENLISTAR] Total acumulado de sucursales: {len(sucursales)}")
        return render_template('enlistar_sucursales.html', sucursales=sucursales)

    except Exception as e:
        print(f"[ENLISTAR] EXCEPCIÓN GENERAL: {str(e)}")
        return render_template('enlistar_sucursales.html', sucursales=[], error=f"Error inesperado: {str(e)}")
@app.route('/actualizar-sucursal', methods=['POST']) #Esta dejar
def actualizar_sucursal():
    try:
        print("[ACTUALIZAR] Iniciando modificación de sucursal...")

        cliente_id = request.form.get("cliente_id")
        external_id = request.form.get("external_id")
        name = request.form.get("name")
        street_name = request.form.get("street_name")
        street_number = request.form.get("street_number")
        city_name = request.form.get("city_name")
        state_name = request.form.get("state_name")
        latitude = request.form.get("latitude")
        longitude = request.form.get("longitude")

        print(f"[ACTUALIZAR] Datos recibidos → cliente_id={cliente_id}, external_id={external_id}")

        # 1. Buscar el AccessToken correcto
        cursor = conexion()
        query = """
            SELECT TOP 1 AccessToken
            FROM ClientesMP
            WHERE ClienteID = ? 
            ORDER BY FechaCreacion DESC
        """
        cursor.execute(query, (cliente_id,))
        row = cursor.fetchone()
        cursor.close()

        if not row:
            print("[ACTUALIZAR] No se encontró AccessToken")
            return redirect("/listar-sucursales")

        access_token = row[0]
        headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}

        # 2. Obtener user_id (necesario para armar la URL)
        resp_user = requests.get("https://api.mercadopago.com/users/me", headers=headers)
        if resp_user.status_code != 200:
            print(f"[ACTUALIZAR] Error al obtener user_id: {resp_user.text}")
            return redirect("/listar-sucursales")

        user_id = resp_user.json().get("id")

        # 3. Obtener el store_id desde el external_id
        url_search = f"https://api.mercadopago.com/users/{user_id}/stores/search"
        search_resp = requests.get(url_search, headers=headers)
        stores = search_resp.json().get("results", [])

        store_id = None
        for s in stores:
            if s.get("external_id") == external_id:
                store_id = s.get("id")
                break

        if not store_id:
            print("[ACTUALIZAR] No se encontró store_id para external_id dado")
            return redirect("/listar-sucursales")

        # 4. Hacer el PATCH a la API de MP
        patch_url = f"https://api.mercadopago.com/users/{user_id}/stores/{store_id}"
        payload = {
            "name": name,
            "external_id": external_id,
            "location": {
                "street_name": street_name,
                "street_number": street_number,
                "city_name": city_name,
                "state_name": state_name,
                "latitude": float(latitude),
                "longitude": float(longitude)
            }
        }

        patch_resp = requests.patch(patch_url, json=payload, headers=headers)
        print(f"[ACTUALIZAR] PATCH status: {patch_resp.status_code}, respuesta: {patch_resp.text}")

        return redirect("/listar-sucursales")

    except Exception as e:
        print(f"[ACTUALIZAR] EXCEPCIÓN: {str(e)}")
        return redirect("/listar-sucursales")

@app.route('/create-store', methods=['POST'])
def create_store():
    try:
        client_web = session.get('cliente_web')
        if not client_web:
            return render_template('create_store.html', create_store_message="Sesión expirada. Vuelva a ingresar.", create_store_message_type="error", clientes=[])

        store_name = request.form.get('store_name')
        external_id = request.form.get('external_id')
        cliente_id = request.form.get('cliente_id')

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
            cursor.close()
            return render_template('create_store.html', create_store_message="No se encontró un AccessToken válido para esta cuenta.", create_store_message_type="error", clientes=clientes)

        access_token, tg, cliente_id = row
        print(f"[CREATE STORE] AccessToken recuperado: {access_token[:6]}...")

        # Obtener el user_id
        user_data_url = f"https://api.mercadopago.com/users/me?access_token={access_token}"
        user_response = requests.get(user_data_url)
        user_json = user_response.json()

        if user_response.status_code != 200:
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
                "latitude": -34.603722,
                "longitude": -58.381592,
                "street_number": "1234",
                "street_name": "Calle genérica",
                "city_name": "12 De Octubre",
                "state_name": "Buenos Aires"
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





@app.route('/api/sucursales-por-cliente', methods=['GET'])
def api_sucursales_por_cliente():
    cliente_web = session.get('cliente_web')
    cliente_id_param = request.args.get('cliente_id')

    if not cliente_web:
        return jsonify([])

    try:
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
        cursor.close()

        sucursales = []

        for access_token, cliente_id in rows:
            if cliente_id_param and str(cliente_id) != cliente_id_param:
                continue

            headers = {"Authorization": f"Bearer {access_token}"}
            user_resp = requests.get("https://api.mercadopago.com/users/me", headers=headers)
            if user_resp.status_code != 200:
                print(f"[API] Error al obtener user_id para cliente {cliente_id}")
                continue

            user_id = user_resp.json().get("id")
            url = f"https://api.mercadopago.com/users/{user_id}/stores/search"
            stores_response = requests.get(url, headers=headers)

            if stores_response.status_code != 200:
                print(f"[API] Error al obtener stores para cliente {cliente_id}: {stores_response.text}")
                continue

            data = stores_response.json()
            results = data.get("results", [])
            for store in results:
                sucursales.append({
                    "external_id": store.get("external_id"),
                    "cliente_id": cliente_id
                })

        return jsonify(sucursales)

    except Exception as e:
        print(f"[API] Error inesperado: {str(e)}")
        return jsonify([])
@app.route('/')
def dashboard():
    if not session.get("usuario"):
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/tokens')
def redirect_tokens():
    return redirect(url_for('generate_tokens'))

@app.route('/crear-sucursal')
def redirect_crear_sucursal():
    return render_template('create_store.html', clientes=[])

#@app.route('/replicar-sucursal')
#def redirect_replicar_sucursal():
#    return render_template('replicar_sucursal.html')

@app.route('/crear-pos')
def redirect_crear_pos():
    return render_template('create_pos.html')

@app.route('/listar-pos')
def redirect_listar_pos():
    return render_template('list_pos.html')

@app.route('/modificar-sucursal')
def redirect_modificar_sucursal():
    return render_template('Modificar_Sucursal.html')



if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
