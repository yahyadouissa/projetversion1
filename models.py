from sqlalchemy import Column, Integer, Float, String, DateTime, func
from database import Base

class SensorReading(Base):
    __tablename__ = "readings"

    id        = Column(Integer, primary_key=True, index=True)
    device_id = Column(String,  nullable=False, default="esp32_01")
    sensor    = Column(String,  nullable=False)
    value     = Column(Float,   nullable=False)
    unit      = Column(String,  nullable=True)
    timestamp = Column(DateTime, default=func.now(), server_default=func.now())

    def to_dict(self):
        return {
            "id":        self.id,
            "device_id": self.device_id,
            "sensor":    self.sensor,
            "value":     self.value,
            "unit":      self.unit or "",
            "timestamp": self.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        }