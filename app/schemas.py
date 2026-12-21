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


class TaoTaiKhoanIn(BaseModel):
    ten_dang_nhap: str = Field(..., min_length=2, max_length=60)
    mat_khau: str = Field(..., min_length=8, max_length=120)
    ho_ten: str = Field(..., min_length=2, max_length=120)
    vai_tro: str = Field(..., pattern="^(sinh_vien|giang_vien|thu_ky_khoa|chu_tich_hd|admin)$")
    ma_lien_ket: str = Field(default="", max_length=60)
    ty_le_tin_chi: float = Field(default=90.0, ge=0.0, le=100.0)
    bi_ky_luat: bool = False


class CapNhatTaiKhoanIn(BaseModel):
    ho_ten: str | None = Field(default=None, min_length=2, max_length=120)
    vai_tro: str | None = Field(default=None, pattern="^(sinh_vien|giang_vien|thu_ky_khoa|chu_tich_hd|admin)$")
    ma_lien_ket: str | None = Field(default=None, max_length=60)
    ty_le_tin_chi: float | None = Field(default=None, ge=0.0, le=100.0)
    bi_ky_luat: bool | None = None


class DatLaiMatKhauIn(BaseModel):
    mat_khau_moi: str = Field(..., min_length=8, max_length=120)


class TaoGiangVienIn(BaseModel):
    ma_gv: str = Field(..., min_length=2, max_length=20)
    ho_ten: str = Field(..., min_length=2, max_length=120)
    hoc_vi: str = Field(..., min_length=2, max_length=30)
    nganh: str = Field(..., min_length=2, max_length=20)
    chuyen_mon: str = Field(default="", max_length=300)
    han_muc: int = Field(default=6, ge=1, le=20)
    email: str = Field(default="", max_length=120)


class CapNhatGiangVienIn(BaseModel):
    ho_ten: str | None = Field(default=None, min_length=2, max_length=120)
    hoc_vi: str | None = Field(default=None, min_length=2, max_length=30)
    nganh: str | None = Field(default=None, min_length=2, max_length=20)
    chuyen_mon: str | None = Field(default=None, max_length=300)
    han_muc: int | None = Field(default=None, ge=1, le=20)
    email: str | None = Field(default=None, max_length=120)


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


class XacNhanGvIn(BaseModel):
    dong_y: bool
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
    ngay_xin_tham_chieu: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    tep_minh_chung: str = Field(default="", max_length=200)
    minh_chung_base64: str | None = None


class YKienGvGiaHanIn(BaseModel):
    dong_thuan: bool
    ghi_chu: str = Field(default="", max_length=500)


class DanhGiaNopBaiIn(BaseModel):
    danh_gia: str = Field(..., pattern="^(dat|yeu_cau_sua)$")
    nhan_xet: str = Field(default="", max_length=800)


class DuyetGiaHanIn(BaseModel):
    chap_nhan: bool
    nguoi_duyet: str = Field(default="thu_ky_khoa", min_length=2, max_length=80)
    ghi_chu: str = Field(default="", max_length=500)


class TaoHoiDongIn(BaseModel):
    ten_hoi_dong: str = Field(..., min_length=4, max_length=200)
    nganh: str = Field(..., min_length=2, max_length=20)
    ngay_bao_ve: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    phong: str = Field(default="", max_length=60)
    chu_tich: str = Field(default="", max_length=80)
    thu_ky_hd: str = Field(default="", max_length=80)
    uy_vien: list[str] = Field(default_factory=list)


class PhanCongBaoVeIn(BaseModel):
    ma_de_tai: str = Field(..., min_length=3, max_length=30)
    ma_gv_phan_bien: str = Field(..., min_length=3, max_length=20)


class ChamDiemBaoVeIn(BaseModel):
    diem_gvhd: float | None = Field(default=None, ge=0.0, le=10.0)
    diem_gvpb: float | None = Field(default=None, ge=0.0, le=10.0)
    diem_hoi_dong: float | None = Field(default=None, ge=0.0, le=10.0)
    nhan_xet_hd: str | None = Field(default=None, max_length=1000)
    chot_diem: bool = False


class NhiemVuAgentIn(BaseModel):
    yeu_cau: str = Field(..., min_length=2, max_length=1500)
    nguoi_yeu_cau: str = Field(default="nguoi_dung", min_length=2, max_length=80)
    tham_so_goi_y: dict | None = None


class XacNhanAgentIn(BaseModel):
    chap_nhan: bool
    nguoi_xac_nhan: str = Field(default="nguoi_dung", min_length=2, max_length=80)


class TaoDotMoiIn(BaseModel):
    ma_dot: str = Field(..., min_length=4, max_length=30)
    ten_dot: str = Field(..., min_length=4, max_length=160)
    ngay_bat_dau: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    ngay_ket_thuc: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    dat_lam_hien_tai: bool = True


class CapNhatMocIn(BaseModel):
    han_nop: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    ten_moc: str | None = Field(default=None, max_length=120)
    mo_ta: str | None = Field(default=None, max_length=400)


class DongHocKyIn(BaseModel):
    ghi_chu: str = Field(default="", max_length=500)


class TaoKhieuNaiIn(BaseModel):
    loai_khieu_nai: str = Field(..., pattern="^(trung_de_tai|gia_han|danh_gia_moc|hoi_dong|khac)$")
    doi_tuong: str = Field(default="", max_length=60)
    tieu_de: str = Field(..., min_length=5, max_length=200)
    noi_dung: str = Field(..., min_length=10, max_length=2000)


class XuLyKhieuNaiIn(BaseModel):
    trang_thai: str = Field(..., pattern="^(dang_xu_ly|da_giai_quyet|tu_choi)$")
    phan_hoi: str = Field(..., min_length=5, max_length=2000)


class TaoDeTaiGoiYIn(BaseModel):
    ten_de_tai: str = Field(..., min_length=5, max_length=300)
    tom_tat: str = Field(..., min_length=10, max_length=2000)
    tu_khoa: str = Field(default="", max_length=300)
    nganh: str = Field(..., min_length=2, max_length=20)
    yeu_cau_ky_nang: str = Field(default="", max_length=400)
    ma_gv: str | None = Field(default=None, max_length=20)
    so_suat: int = Field(default=1, ge=1, le=5)


class CapNhatTrangThaiGoiYIn(BaseModel):
    trang_thai: str = Field(..., pattern="^(mo|dong)$")
