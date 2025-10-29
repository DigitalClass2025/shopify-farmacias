from app.database import SessionLocal, engine
from app.models import Base, Farmacia, EmailCorporativo

print("🔄 Creando tablas...")
Base.metadata.create_all(bind=engine)

print("🔄 Conectando a la base de datos...")
db = SessionLocal()

try:
    print("🔄 Verificando si ya existen farmacias...")
    existing = db.query(Farmacia).first()
    if existing:
        print("⚠️  Ya existen farmacias en la base de datos")
        respuesta = input("¿Quieres eliminar todo y recrear? (si/no): ")
        if respuesta.lower() == 'si':
            db.query(EmailCorporativo).delete()
            db.query(Farmacia).delete()
            db.commit()
            print("✅ Datos anteriores eliminados")
        else:
            print("❌ Operación cancelada")
            db.close()
            exit()
    
    print("\n🔄 Agregando 14 farmacias...")
    farmacias = [
        Farmacia(nombre="Farma Leal", codigo_acceso="123", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="Farmacia Alivio", codigo_acceso="456", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="Farmacia Batres", codigo_acceso="789", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="Farmacia Brasil", codigo_acceso="111", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="Farmacia Carol", codigo_acceso="222", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="FarmaGo", codigo_acceso="333", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="Farmacia Medikit", codigo_acceso="444", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="Farmacia PuntoFarma", codigo_acceso="555", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="FARMACIAS VIDA", codigo_acceso="666", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="Farmaconal", codigo_acceso="777", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="FARMAVALUE", codigo_acceso="888", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="JI Cohen", codigo_acceso="999", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="Laboratorio Examedi", codigo_acceso="101", email="desarrollodigitalclass@gmail.com"),
        Farmacia(nombre="LEVIC", codigo_acceso="102", email="desarrollodigitalclass@gmail.com"),
    ]

    for farmacia in farmacias:
        db.add(farmacia)
        print(f"  ✅ {farmacia.nombre:30} - Código: {farmacia.codigo_acceso}")

    db.flush()

    print("\n🔄 Agregando email corporativo...")
    email_data = {
        "email": "desarrollodigitalclass@gmail.com",
        "nombre": "Notificaciones Corporativas",
        "descripcion": "DigitalClass y Alivio Matriz - Todos los emails corporativos"
    }
    
    existing = db.query(EmailCorporativo).filter_by(email=email_data["email"]).first()
    if not existing:
        email_corp = EmailCorporativo(**email_data)
        db.add(email_corp)
        print(f"  ✅ {email_data['nombre']}")
        print(f"     📧 {email_data['email']}")
    else:
        print(f"  ⚠️  Email {email_data['email']} ya existe")

    print("\n🔄 Guardando en la base de datos...")
    db.commit()
    
    print("\n" + "="*70)
    print("✅ DATOS INICIALES CREADOS EXITOSAMENTE - 14 FARMACIAS")
    print("="*70)
    print("\n📋 Farmacias creadas con sus códigos de acceso:\n")
    
    # Mostrar en columnas
    farmacias_guardadas = db.query(Farmacia).order_by(Farmacia.nombre).all()
    for f in farmacias_guardadas:
        print(f"  • {f.nombre:30} → Código: {f.codigo_acceso}")
    
    print("\n📧 Email corporativo configurado:")
    print("  • desarrollodigitalclass@gmail.com")
    print("    (Recibirá notificaciones para DigitalClass y Alivio Matriz)")
    
    print("\n🔗 Accede a tu app en: http://localhost:8000")
    print("   Usa cualquiera de los códigos de arriba para ingresar\n")

except Exception as e:
    print(f"\n❌ Error: {e}")
    db.rollback()
finally:
    db.close()