from fastapi import FastAPI, Request, Depends, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from . import models, database
import os
from itsdangerous import URLSafeTimedSerializer
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from dotenv import load_dotenv
from decimal import Decimal

# Cargar variables de entorno
load_dotenv()

app = FastAPI()

# Crear tablas si no existen
models.Base.metadata.create_all(bind=database.engine)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "static"))

# 🔐 Configuración de seguridad
SECRET_KEY = os.getenv("SECRET_KEY", "c1l2a3s4s.")
serializer = URLSafeTimedSerializer(SECRET_KEY)

# 📧 CONFIGURACIÓN DE EMAIL
EMAIL_CONFIG = {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "sender_email": os.getenv("SENDER_EMAIL"),
    "sender_password": os.getenv("SENDER_PASSWORD"),
    "sender_name": "Sistema Shopify - Notificaciones"
}

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


# 🔄 Funciones para obtener datos dinámicos de la BD
def get_pharmacy_codes(db: Session):
    """Obtiene códigos de farmacias desde la base de datos"""
    farmacias = db.query(models.Farmacia).filter_by(activa=True).all()
    return {f.nombre: f.codigo_acceso for f in farmacias}


def get_pharmacy_emails(db: Session):
    """Obtiene emails de farmacias desde la base de datos"""
    farmacias = db.query(models.Farmacia).filter_by(activa=True).all()
    return {f.nombre: [f.email] for f in farmacias}


def get_corporate_emails(db: Session):
    """Obtiene emails corporativos desde la base de datos"""
    emails = db.query(models.EmailCorporativo).filter_by(activo=True).all()
    return [e.email for e in emails]


# 📧 Función principal para enviar emails
def send_order_email(pharmacy_name: str, order_data: dict, db: Session):
    """Envía emails diferenciados"""
    try:
        pharmacy_emails_dict = get_pharmacy_emails(db)
        corporate_emails_list = get_corporate_emails(db)
        
        # Enviar a farmacia (sin precio)
        if pharmacy_name in pharmacy_emails_dict:
            send_pharmacy_email(pharmacy_name, order_data, pharmacy_emails_dict[pharmacy_name])
        
        # Enviar a corporativos (con todo)
        send_corporate_email(pharmacy_name, order_data, corporate_emails_list)
        
        return True
    except Exception as e:
        print(f"❌ Error enviando emails: {e}")
        return False


def send_pharmacy_email(pharmacy_name: str, order_data: dict, recipients: list):
    """Email para FARMACIA - SIN precio"""
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"🛒 Nuevo Pedido #{order_data['order_id']} - {pharmacy_name}"
        msg['From'] = f"{EMAIL_CONFIG['sender_name']} <{EMAIL_CONFIG['sender_email']}>"
        msg['To'] = ", ".join(recipients)
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                           color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                .order-info {{ background: white; padding: 20px; border-radius: 8px; margin: 20px 0; 
                              box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                .info-row {{ display: flex; padding: 12px 0; border-bottom: 1px solid #eee; }}
                .info-label {{ font-weight: bold; min-width: 180px; color: #667eea; }}
                .info-value {{ flex: 1; }}
                .status {{ display: inline-block; padding: 6px 12px; border-radius: 20px; 
                          font-size: 14px; font-weight: bold; }}
                .status-en-proceso {{ background: #fff3cd; color: #856404; }}
                .status-entregado {{ background: #d4edda; color: #155724; }}
                .status-cancelado {{ background: #f8d7da; color: #721c24; }}
                .product-item {{ background: #f0f4ff; padding: 15px; margin: 10px 0; 
                               border-left: 4px solid #667eea; border-radius: 4px; }}
                .footer {{ text-align: center; margin-top: 30px; color: #888; font-size: 12px; }}
                h1 {{ margin: 0; font-size: 28px; }}
                h2 {{ color: #667eea; margin-top: 0; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🛒 Nuevo Pedido Recibido</h1>
                    <p style="margin: 10px 0 0 0; font-size: 18px;">Pedido #{order_data['order_id']}</p>
                </div>
                
                <div class="content">
                    <h2>📦 Detalles del Pedido</h2>
                    
                    <div class="order-info">
                        <div class="info-row">
                            <div class="info-label">🏥 Farmacia:</div>
                            <div class="info-value"><strong>{pharmacy_name}</strong></div>
                        </div>
                        <div class="info-row">
                            <div class="info-label">📋 ID Pedido:</div>
                            <div class="info-value">#{order_data['order_id']}</div>
                        </div>
                        <div class="info-row">
                            <div class="info-label">📅 Fecha:</div>
                            <div class="info-value">{order_data['purchase_date']}</div>
                        </div>
                        <div class="info-row">
                            <div class="info-label">📊 Estado:</div>
                            <div class="info-value">
                                <span class="status status-{order_data['shipping_status'].lower().replace(' ', '-')}">
                                    {order_data['shipping_status']}
                                </span>
                            </div>
                        </div>
                    </div>
                    
                    <h2>💊 Productos del Pedido</h2>
                    <div class="order-info">
                        <div class="product-item">
                            <div style="font-size: 18px; font-weight: bold; color: #667eea; margin-bottom: 8px;">
                                {order_data['product_name']}
                            </div>
                            <div style="margin-bottom: 8px;">
                                <strong>📝 Descripción:</strong> {order_data['product_description']}
                            </div>
                            <div style="margin-bottom: 8px;">
                                <strong>🔢 Cantidad solicitada:</strong> <span style="font-size: 20px; color: #667eea; font-weight: bold;">{order_data['quantity']}</span> unidad(es)
                            </div>
                            <div style="margin-bottom: 8px;">
                                <strong>🆔 ID Producto:</strong> {order_data.get('product_id', 'N/A')}
                            </div>
                            <div>
                                <strong>💳 Método de pago:</strong> {order_data['payment_method']}
                            </div>
                        </div>
                    </div>
                    
                    <h2>👤 Información del Cliente</h2>
                    <div class="order-info">
                        <div class="info-row">
                            <div class="info-label">👤 Nombre:</div>
                            <div class="info-value">{order_data['customer_name']}</div>
                        </div>
                        <div class="info-row">
                            <div class="info-label">📧 Email:</div>
                            <div class="info-value">{order_data['customer_email']}</div>
                        </div>
                        <div class="info-row">
                            <div class="info-label">📱 Teléfono:</div>
                            <div class="info-value">{order_data['customer_phone'] or 'No proporcionado'}</div>
                        </div>
                        <div class="info-row">
                            <div class="info-label">🌍 País:</div>
                            <div class="info-value">{order_data['customer_country']}</div>
                        </div>
                    </div>
                    
                    <h2>📍 Dirección de Envío</h2>
                    <div class="order-info">
                        <div class="info-value" style="padding: 10px;">{order_data['shipping_address']}</div>
                    </div>
                    
                    <h2>🧾 Dirección de Facturación</h2>
                    <div class="order-info">
                        <div class="info-value" style="padding: 10px;">{order_data['billing_address']}</div>
                    </div>
                    
                    <div class="footer">
                        <p>📦 Prepara este pedido lo antes posible</p>
                        <p>🔗 Accede al panel: <a href="http://gpoaliviosalud.com">Sistema de Pedidos</a></p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(html_content, 'html'))
        
        with smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port']) as server:
            server.starttls()
            server.login(EMAIL_CONFIG['sender_email'], EMAIL_CONFIG['sender_password'])
            server.send_message(msg)
        
        print(f"✅ Email enviado a FARMACIA {pharmacy_name}")
        
    except Exception as e:
        print(f"❌ Error enviando email a farmacia: {e}")


def send_corporate_email(pharmacy_name: str, order_data: dict, recipients: list):
    """Email para ALIVIO y DIGITALCLASS - CON precios"""
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"📊 [CORPORATIVO] Pedido #{order_data['order_id']} - {pharmacy_name}"
        msg['From'] = f"{EMAIL_CONFIG['sender_name']} <{EMAIL_CONFIG['sender_email']}>"
        msg['To'] = ", ".join(recipients)
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%); 
                           color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .corporate-badge {{ background: #f39c12; color: white; padding: 5px 15px; 
                                   border-radius: 20px; font-size: 12px; font-weight: bold; }}
                .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                .order-info {{ background: white; padding: 20px; border-radius: 8px; margin: 20px 0; 
                              box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                .info-row {{ display: flex; padding: 12px 0; border-bottom: 1px solid #eee; }}
                .info-label {{ font-weight: bold; min-width: 180px; color: #2c3e50; }}
                .info-value {{ flex: 1; }}
                .product-item {{ background: #e8f4f8; padding: 15px; margin: 10px 0; 
                               border-left: 4px solid #2c3e50; border-radius: 4px; }}
                .price-highlight {{ font-size: 24px; color: #27ae60; font-weight: bold; }}
                h2 {{ color: #2c3e50; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <div class="corporate-badge">REPORTE CORPORATIVO</div>
                    <h1>📊 Nuevo Pedido Registrado</h1>
                    <p style="margin: 10px 0 0 0; font-size: 18px;">Pedido #{order_data['order_id']}</p>
                </div>
                
                <div class="content">
                    <h2>💊 Detalles del Producto</h2>
                    <div class="order-info">
                        <div class="product-item">
                            <div style="font-size: 18px; font-weight: bold; margin-bottom: 8px;">
                                {order_data['product_name']}
                            </div>
                            <div style="margin-bottom: 8px;">
                                <strong>🏥 Farmacia:</strong> {pharmacy_name}
                            </div>
                            <div style="margin-bottom: 8px;">
                                <strong>🆔 ID Producto:</strong> {order_data.get('product_id', 'N/A')}
                            </div>
                            <div style="margin-bottom: 15px;">
                                <strong>🔢 Cantidad:</strong> {order_data['quantity']} unidad(es)
                            </div>
                            <div style="background: #d5f4e6; padding: 15px; border-radius: 8px; text-align: center;">
                                <div style="font-size: 14px; color: #27ae60; margin-bottom: 5px;">💰 PRECIO UNITARIO</div>
                                <div class="price-highlight">${order_data['price']}</div>
                            </div>
                        </div>
                    </div>
                    
                    <h2>👤 Cliente</h2>
                    <div class="order-info">
                        <div class="info-row">
                            <div class="info-label">👤 Nombre:</div>
                            <div class="info-value">{order_data['customer_name']}</div>
                        </div>
                        <div class="info-row">
                            <div class="info-label">📧 Email:</div>
                            <div class="info-value">{order_data['customer_email']}</div>
                        </div>
                        <div class="info-row">
                            <div class="info-label">📱 Teléfono:</div>
                            <div class="info-value">{order_data['customer_phone'] or 'N/A'}</div>
                        </div>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(html_content, 'html'))
        
        with smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port']) as server:
            server.starttls()
            server.login(EMAIL_CONFIG['sender_email'], EMAIL_CONFIG['sender_password'])
            server.send_message(msg)
        
        print(f"✅ Email CORPORATIVO enviado")
        
    except Exception as e:
        print(f"❌ Error enviando email corporativo: {e}")


def get_current_pharmacy(request: Request) -> str:
    """Obtiene la farmacia autenticada"""
    token = request.cookies.get("pharmacy_session")
    if not token:
        return None
    try:
        pharmacy = serializer.loads(token, max_age=86400)
        return pharmacy
    except:
        return None


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    pharmacy = get_current_pharmacy(request)
    if pharmacy:
        return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@app.post("/login", response_class=HTMLResponse)
def login_submit(request: Request, codigo: str = Form(...), db: Session = Depends(get_db)):
    pharmacy_codes = get_pharmacy_codes(db)
    
    pharmacy_name = None
    for pharmacy, code in pharmacy_codes.items():
        if code == codigo:
            pharmacy_name = pharmacy
            break
    
    if not pharmacy_name:
        return templates.TemplateResponse("login.html", {
            "request": request, 
            "error": "Código incorrecto. Intenta de nuevo."
        })
    
    token = serializer.dumps(pharmacy_name)
    response = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        key="pharmacy_session",
        value=token,
        httponly=True,
        max_age=86400,
        samesite="lax"
    )
    return response


@app.get("/logout")
def logout():
    response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie("pharmacy_session")
    return response


@app.get("/", response_class=HTMLResponse)
def read_root(request: Request, db: Session = Depends(get_db)):
    pharmacy = get_current_pharmacy(request)
    if not pharmacy:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    # Buscar farmacia en BD
    farmacia_obj = db.query(models.Farmacia).filter_by(nombre=pharmacy).first()
    if not farmacia_obj:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    # Obtener pedidos de esta farmacia
    pedidos = db.query(models.Pedido).filter_by(farmacia_id=farmacia_obj.id).all()
    
    return templates.TemplateResponse("index.html", {
        "request": request, 
        "orders": pedidos,
        "pharmacy_name": pharmacy
    })


@app.post("/webhook/orders")
async def webhook_orders(request: Request, db: Session = Depends(get_db)):
    try:
        data = await request.json()
        
        customer = data.get("customer", {})
        shipping = data.get("shipping_address", {}) or {}
        billing = data.get("billing_address", {}) or {}
        
        full_shipping = ", ".join(filter(None, [
            shipping.get("address1"), shipping.get("address2"),
            shipping.get("city"), shipping.get("province"),
            shipping.get("zip"), shipping.get("country")
        ]))
        
        full_billing = ", ".join(filter(None, [
            billing.get("address1"), billing.get("address2"),
            billing.get("city"), billing.get("province"),
            billing.get("zip"), billing.get("country")
        ]))
        
        payment_method = data.get("gateway")
        if not payment_method:
            payment_methods = data.get("payment_gateway_names", [])
            payment_method = payment_methods[0] if payment_methods else "No especificado"
        
        order_id = str(data.get("order_number"))
        
        if data.get("cancelled_at"):
            shipping_status = "Cancelado"
        elif data.get("fulfillment_status") == "fulfilled":
            shipping_status = "Entregado"
        elif data.get("fulfillment_status") == "partial":
            shipping_status = "Parcialmente enviado"
        else:
            shipping_status = "En proceso"
        
        # Procesar cada producto del pedido
        for line_item in data.get("line_items", []):
            pharmacy_vendor = line_item.get("vendor")
            
            # Buscar farmacia en BD
            farmacia = db.query(models.Farmacia).filter_by(nombre=pharmacy_vendor).first()
            if not farmacia:
                print(f"⚠️ Farmacia '{pharmacy_vendor}' no encontrada en BD")
                continue
            
            # Buscar o crear cliente
            cliente_id = customer.get("id")
            cliente = db.query(models.Cliente).filter_by(id=cliente_id).first()
            if not cliente:
                cliente = models.Cliente(
                    id=cliente_id,
                    nombre=f"{customer.get('first_name','')} {customer.get('last_name','')}".strip(),
                    email=data.get("email"),
                    telefono=shipping.get("phone"),
                    pais=shipping.get("country")
                )
                db.add(cliente)
                db.flush()
            
            # Buscar o crear producto
            producto_id = line_item.get("product_id")
            producto = db.query(models.Producto).filter_by(id=producto_id).first()
            if not producto:
                producto = models.Producto(
                    id=producto_id,
                    nombre=line_item.get("name"),
                    descripcion=line_item.get("title"),
                    precio=Decimal(str(line_item.get("price", 0))),
                    farmacia_id=farmacia.id
                )
                db.add(producto)
                db.flush()
            
            # Buscar si el pedido ya existe
            pedido_existente = db.query(models.Pedido).filter_by(order_id=order_id).first()
            
            if pedido_existente:
                # Actualizar estado del pedido existente
                pedido_existente.estado_envio = shipping_status
                db.add(pedido_existente)
            else:
                # Crear nuevo pedido
                pedido = models.Pedido(
                    order_id=order_id,
                    farmacia_id=farmacia.id,
                    cliente_id=cliente_id,
                    fecha_pedido=datetime.fromisoformat(data.get("created_at").replace("Z", "+00:00")),
                    estado_envio=shipping_status,
                    metodo_pago=payment_method,
                    direccion_envio=full_shipping,
                    direccion_facturacion=full_billing,
                    total=Decimal(str(line_item.get("price", 0))) * line_item.get("quantity", 1)
                )
                db.add(pedido)
                db.flush()
                
                # Crear detalle del pedido
                detalle = models.DetallePedido(
                    pedido_id=pedido.id,
                    producto_id=producto_id,
                    cantidad=line_item.get("quantity", 1),
                    precio_unitario=Decimal(str(line_item.get("price", 0))),
                    subtotal=Decimal(str(line_item.get("price", 0))) * line_item.get("quantity", 1)
                )
                db.add(detalle)
                
                # 📧 Enviar emails de notificación
                email_data = {
                    "order_id": order_id,
                    "product_name": line_item.get("name"),
                    "product_description": line_item.get("title"),
                    "price": line_item.get("price", 0),
                    "quantity": line_item.get("quantity", 1),
                    "product_id": producto_id,
                    "purchase_date": data.get("created_at", "")[:19].replace("T", " ") if data.get("created_at") else datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "customer_name": f"{customer.get('first_name','')} {customer.get('last_name','')}".strip(),
                    "customer_email": data.get("email", ""),
                    "customer_phone": shipping.get("phone"),
                    "customer_country": shipping.get("country", ""),
                    "customer_id": cliente_id,
                    "shipping_status": shipping_status,
                    "shipping_address": full_shipping,
                    "billing_address": full_billing,
                    "payment_method": payment_method
                }
                
                send_order_email(pharmacy_vendor, email_data, db)
        
        db.commit()
        return {"status": "ok"}
        
    except Exception as e:
        db.rollback()
        print("Error webhook:", e)
        return {"status": "error", "detail": str(e)}