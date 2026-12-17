"""Các Pydantic schema đầu vào cho API FastAPI."""
from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    ten_dang_nhap: str = Field(..., min_length=2, max_length=60)
    mat_khau: str = Field(..., min_length=1, max_length=120)


class DoiMatKhauIn(BaseModel):
    mat_khau_cu: str = Field(..., min_length=1, max_length=120)
    mat_khau_moi: str = Field(..., min_length=8, max_length=120)


class CapNhatTrangThaiTkIn(BaseModel):
    trang_thai: str = Field(..., pattern="^(hoat_dong|khoa)$")


class KiemTraTrungIn(BaseModel):
    ten_de_tai: str = Field(..., min_length=5, max_length=300)
    tom_tat: str = Field(default="", max_length=2000)
    tu_khoa: str = Field(default="", max_length=300)
    top_k: int = Field(default=5, ge=1, le=20)


class DangKyDeTaiIn(BaseModel):
    ten_de_tai: str = Field(..., min_length=5, max_length=300)
    tom_tat: str = Field(..., min_length=10, max_length=2000)
    tu_khoa: str = Field(default="", max_length=300)
    nganh: str = Field(..., min_length=2, max_length=20)
    ma_sv: str = Field(..., min_length=3, max_length=30)
    ho_ten_sv: str = Field(..., min_length=2, max_length=120)
    ma_gv: str = Field(..., min_length=3, max_length=20)
    duyet_ngoai_le_trung: bool = False


class DuyetDeTaiIn(BaseModel):
    chap_nhan: bool
    ghi_chu: str = Field(default="", max_length=500)


class HuyDeTaiIn(BaseModel):
    ly_do: str = Field(..., min_length=3, max_length=500)


class HoiRagIn(BaseModel):
    cau_hoi: str = Field(..., min_length=2, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)


class NopBaiMocIn(BaseModel):
    ma_moc: str = Field(..., pattern="^M[1-5]$")
    ten_tep: str = Field(default="", max_length=200)
    du_lieu_base64: str | None = None
    ghi_chu: str = Field(default="", max_length=500)
    ngay_nop_tham_chieu: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class ChayNhacMocIn(BaseModel):
    ngay_tham_chieu: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    so_ngay_truoc: int = Field(default=3, ge=0, le=30)


class TaoGiaHanIn(BaseModel):
    ma_sv: str = Field(..., min_length=3, max_length=30)
    ma_moc: str = Field(..., min_length=2, max_length=10)
    so_ngay_xin: int = Field(..., ge=1, le=7)
    ly_do: str = Field(..., min_length=5, max_length=500)


class DuyetGiaHanIn(BaseModel):
    chap_nhan: bool
    nguoi_duyet: str = Field(default="thu_ky_khoa", min_length=2, max_length=80)
    ghi_chu: str = Field(default="", max_length=500)


class NhiemVuAgentIn(BaseModel):
    yeu_cau: str = Field(..., min_length=2, max_length=1500)
    nguoi_yeu_cau: str = Field(default="nguoi_dung", min_length=2, max_length=80)
    tham_so_goi_y: dict | None = None


class XacNhanAgentIn(BaseModel):
    chap_nhan: bool
    nguoi_xac_nhan: str = Field(default="nguoi_dung", min_length=2, max_length=80)
