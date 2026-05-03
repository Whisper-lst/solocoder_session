from typing import Tuple, Optional
from dataclasses import dataclass
import math


@dataclass
class GeoPoint:
    latitude: float
    longitude: float
    
    def __post_init__(self):
        if not (-90 <= self.latitude <= 90):
            raise ValueError(f"Latitude must be between -90 and 90, got {self.latitude}")
        if not (-180 <= self.longitude <= 180):
            raise ValueError(f"Longitude must be between -180 and 180, got {self.longitude}")
    
    def to_tuple(self) -> Tuple[float, float]:
        return (self.latitude, self.longitude)
    
    @classmethod
    def from_tuple(cls, coords: Tuple[float, float]) -> 'GeoPoint':
        return cls(latitude=coords[0], longitude=coords[1])
    
    def __repr__(self):
        return f"GeoPoint(lat={self.latitude}, lon={self.longitude})"


class GeoCalculator:
    EARTH_RADIUS_KM = 6371.0
    EARTH_RADIUS_MILES = 3959.0
    
    @classmethod
    def haversine_distance(
        cls,
        point1: GeoPoint,
        point2: GeoPoint,
        unit: str = 'km'
    ) -> float:
        lat1 = math.radians(point1.latitude)
        lon1 = math.radians(point1.longitude)
        lat2 = math.radians(point2.latitude)
        lon2 = math.radians(point2.longitude)
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        if unit == 'mi':
            return cls.EARTH_RADIUS_MILES * c
        else:
            return cls.EARTH_RADIUS_KM * c
    
    @classmethod
    def distance_between(
        cls,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
        unit: str = 'km'
    ) -> float:
        point1 = GeoPoint(lat1, lon1)
        point2 = GeoPoint(lat2, lon2)
        return cls.haversine_distance(point1, point2, unit)
    
    @classmethod
    def is_within_radius(
        cls,
        center: GeoPoint,
        point: GeoPoint,
        radius: float,
        unit: str = 'km'
    ) -> bool:
        distance = cls.haversine_distance(center, point, unit)
        return distance <= radius
    
    @classmethod
    def get_bounding_box(
        cls,
        center: GeoPoint,
        radius: float,
        unit: str = 'km'
    ) -> Tuple[float, float, float, float]:
        if unit == 'mi':
            radius_km = radius * 1.60934
        else:
            radius_km = radius
        
        lat_rad = math.radians(center.latitude)
        
        delta_lat = radius_km / cls.EARTH_RADIUS_KM
        delta_lon = radius_km / (cls.EARTH_RADIUS_KM * math.cos(lat_rad))
        
        delta_lat_deg = math.degrees(delta_lat)
        delta_lon_deg = math.degrees(delta_lon)
        
        min_lat = center.latitude - delta_lat_deg
        max_lat = center.latitude + delta_lat_deg
        min_lon = center.longitude - delta_lon_deg
        max_lon = center.longitude + delta_lon_deg
        
        min_lat = max(-90, min_lat)
        max_lat = min(90, max_lat)
        
        return (min_lat, min_lon, max_lat, max_lon)


@dataclass
class GeoSearchQuery:
    center: GeoPoint
    radius: float
    unit: str = 'km'
    sort_by_distance: bool = True
    ascending: bool = True
    min_distance: Optional[float] = None
    geo_field: str = 'location'


@dataclass
class GeoSearchResult:
    document: object
    distance: float
    score: float
    location: GeoPoint
    matched_terms: set = None
    rank_details: dict = None
