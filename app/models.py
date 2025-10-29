from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP, DECIMAL, BigInteger, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

class Farmacia(Base):
    __tablename__ = "farmacias"
    
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False, index=True)
    codigo_acceso = Column(String(50), nullable=False)
    email = Column(String(255), nullable=False)
    telefono = Column(String(20))
    direccion = Column(Text)
    activa = Column(Boolean, default=True)
    fecha_registro = Column(TIMESTAMP, server_default=func.now())
    
    # Relaciones
    productos = relationship("Producto", back_populates="farmacia")
    pedidos = relationship("Pedido", back_populates="farmacia")


class EmailCorporativo(Base):
    __tablename__ = "emails_corporativos"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False)
    nombre = Column(String(100), nullable=False)
    descripcion = Column(Text)
    activo = Column(Boolean, default=True)


class Cliente(Base):
    __tablename__ = "clientes"
    
    id = Column(BigInteger, primary_key=True)
    nombre = Column(String(200), nullable=False)
    email = Column(String(255), index=True)
    telefono = Column(String(20))
    pais = Column(String(100))
    fecha_registro = Column(TIMESTAMP, server_default=func.now())
    
    # Relaciones
    pedidos = relationship("Pedido", back_populates="cliente")


class Producto(Base):
    __tablename__ = "productos"
    
    id = Column(BigInteger, primary_key=True)
    nombre = Column(String(255), nullable=False)
    descripcion = Column(Text)
    precio = Column(DECIMAL(10, 2))
    farmacia_id = Column(Integer, ForeignKey("farmacias.id"))
    inventario_disponible = Column(Integer, default=0)
    activo = Column(Boolean, default=True)
    fecha_registro = Column(TIMESTAMP, server_default=func.now())
    
    # Relaciones
    farmacia = relationship("Farmacia", back_populates="productos")
    detalles_pedidos = relationship("DetallePedido", back_populates="producto")


class Pedido(Base):
    __tablename__ = "pedidos"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(50), unique=True, nullable=False, index=True)
    farmacia_id = Column(Integer, ForeignKey("farmacias.id"), index=True)
    cliente_id = Column(BigInteger, ForeignKey("clientes.id"), index=True)
    fecha_pedido = Column(TIMESTAMP, nullable=False)
    estado_envio = Column(String(50), default='En proceso')
    metodo_pago = Column(String(100))
    direccion_envio = Column(Text)
    direccion_facturacion = Column(Text)
    total = Column(DECIMAL(10, 2))
    fecha_registro = Column(TIMESTAMP, server_default=func.now())
    
    # Relaciones
    farmacia = relationship("Farmacia", back_populates="pedidos")
    cliente = relationship("Cliente", back_populates="pedidos")
    detalles = relationship("DetallePedido", back_populates="pedido", cascade="all, delete-orphan")


class DetallePedido(Base):
    __tablename__ = "detalle_pedidos"
    
    id = Column(Integer, primary_key=True, index=True)
    pedido_id = Column(Integer, ForeignKey("pedidos.id", ondelete="CASCADE"), index=True)
    producto_id = Column(BigInteger, ForeignKey("productos.id"), index=True)
    cantidad = Column(Integer, nullable=False)
    precio_unitario = Column(DECIMAL(10, 2), nullable=False)
    subtotal = Column(DECIMAL(10, 2), nullable=False)
    fecha_registro = Column(TIMESTAMP, server_default=func.now())
    
    # Relaciones
    pedido = relationship("Pedido", back_populates="detalles")
    producto = relationship("Producto", back_populates="detalles_pedidos")


# Modelo de compatibilidad (para mantener el código legacy funcionando)
class Order(Base):
    """Modelo legacy para compatibilidad con código existente"""
    __tablename__ = "orders_legacy"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(50), index=True)
    pharmacy_vendor = Column(String(100))
    product_name = Column(String(255))
    product_description = Column(Text)
    price = Column(DECIMAL(10, 2))
    purchase_date = Column(String(50))
    customer_name = Column(String(200))
    customer_country = Column(String(100))
    customer_phone = Column(String(20))
    shipping_status = Column(String(50))
    shipping_address = Column(Text)
    billing_address = Column(Text)
    customer_email = Column(String(255))
    quantity = Column(Integer)
    payment_method = Column(String(100))
    product_id = Column(BigInteger)
    customer_id = Column(BigInteger)
    inventory_left = Column(Integer)