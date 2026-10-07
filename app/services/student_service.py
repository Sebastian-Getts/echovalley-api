"""
Student service - Business logic layer for students
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.repositories.student_repository import StudentRepository
from app.core.exceptions import BadRequestException, NotFoundException


class StudentService:
    """Student service"""

    def __init__(self, db: Session):
        self.repository = StudentRepository(db)
        self.db = db

    def get_students(
        self,
        skip: int = 0,
        limit: int = 10,
        grade: Optional[str] = None,
        class_name: Optional[str] = None,
        search: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get student list with filters"""
        items, total = self.repository.search(
            skip=skip,
            limit=limit,
            grade=grade,
            class_name=class_name,
            search=search
        )

        # Format response data
        formatted_items = []
        for student in items:
            # Convert grade number to string
            grade_str = None
            if student.grade:
                grade_map = {7: "初一", 8: "初二", 9: "初三"}
                grade_str = grade_map.get(student.grade)

            formatted_items.append({
                "id": student.id,
                "student_id": student.student_id,
                "name": student.real_name or "",
                "grade": grade_str,
                "class": f"{student.grade}班" if student.grade else None,
                "created_at": student.created_at.isoformat() if student.created_at else None
            })

        return {
            "total": total,
            "items": formatted_items
        }

    def create_student(self, student_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new student"""
        # Check if student_id already exists
        if self.repository.exists_by_student_id(student_data["student_id"]):
            raise BadRequestException("学号已存在")

        # Convert grade string to number
        grade_map = {"初一": 7, "初二": 8, "初三": 9}
        if "grade" in student_data and student_data["grade"] in grade_map:
            student_data["grade"] = grade_map[student_data["grade"]]

        # Extract class number from class string (e.g., "1班" -> 1)
        if "class" in student_data:
            class_str = student_data.pop("class")
            # Try to extract number from class string
            try:
                class_num = int(''.join(filter(str.isdigit, class_str)))
                student_data["grade"] = class_num  # Store in grade field temporarily
            except:
                pass

        # Map field names
        mapped_data = {
            "student_id": student_data["student_id"],
            "real_name": student_data.get("name"),
            "grade": student_data.get("grade"),
            "password_hash": "default_hash"  # Default password hash for mock
        }

        student = self.repository.create(mapped_data)

        # Format response
        grade_str = None
        if student.grade:
            grade_map_reverse = {7: "初一", 8: "初二", 9: "初三"}
            grade_str = grade_map_reverse.get(student.grade)

        return {
            "id": student.id,
            "student_id": student.student_id,
            "name": student.real_name or "",
            "grade": grade_str,
            "class": f"{student.grade}班" if student.grade else None,
            "created_at": student.created_at.isoformat() if student.created_at else None
        }

    def update_student(self, student_id: int, student_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update student information"""
        student = self.repository.get(student_id)
        if not student:
            raise NotFoundException("学生不存在")

        # Convert grade string to number if provided
        if "grade" in student_data:
            grade_map = {"初一": 7, "初二": 8, "初三": 9}
            if student_data["grade"] in grade_map:
                student_data["grade"] = grade_map[student_data["grade"]]

        # Map field names
        mapped_data = {}
        if "name" in student_data:
            mapped_data["real_name"] = student_data["name"]
        if "student_id" in student_data:
            mapped_data["student_id"] = student_data["student_id"]
        if "grade" in student_data:
            mapped_data["grade"] = student_data["grade"]

        updated_student = self.repository.update(student_id, mapped_data)
        if not updated_student:
            raise NotFoundException("学生不存在")

        # Format response
        grade_str = None
        if updated_student.grade:
            grade_map_reverse = {7: "初一", 8: "初二", 9: "初三"}
            grade_str = grade_map_reverse.get(updated_student.grade)

        return {
            "id": updated_student.id,
            "student_id": updated_student.student_id,
            "name": updated_student.real_name or "",
            "grade": grade_str,
            "class": f"{updated_student.grade}班" if updated_student.grade else None,
            "updated_at": updated_student.updated_at.isoformat() if updated_student.updated_at else None
        }

    def delete_student(self, student_id: int) -> None:
        """Delete a student"""
        if not self.repository.delete(student_id):
            raise NotFoundException("学生不存在")

    # ---------- CSV bulk operations (#13) ---------------------------------

    # Columns accepted by the admin template: 学号, 姓名, 年级, 班级
    _CSV_HEADER_ALIASES = {
        "学号": "student_id",
        "student_id": "student_id",
        "姓名": "name",
        "name": "name",
        "年级": "grade",
        "grade": "grade",
        "班级": "class",
        "class": "class",
    }

    def import_students_csv(self, content: bytes) -> Dict[str, Any]:
        """Import students from the admin CSV template.

        Accepted columns (header row required, Chinese or English names):
            学号 / student_id   — required, unique
            姓名 / name         — required
            年级 / grade        — 初一/初二/初三 or 7/8/9
            班级 / class        — parsed for validation only

        NOTE: t_students has no class column, so the 班级 value cannot be
        persisted yet. It is validated and reported back as a warning rather
        than silently discarded.

        Returns ``{success_count, failed_count, failed_items, warnings}``.
        Rows are processed independently: a bad row does not abort the file.
        """
        import csv
        import io

        text = content.decode("utf-8-sig", errors="replace")
        reader = csv.reader(io.StringIO(text))

        try:
            raw_header = next(reader)
        except StopIteration:
            raise BadRequestException("CSV 文件为空")

        header = [
            self._CSV_HEADER_ALIASES.get(cell.strip(), cell.strip())
            for cell in raw_header
        ]
        if "student_id" not in header or "name" not in header:
            raise BadRequestException(
                "CSV 缺少必要列：需要「学号」和「姓名」（或 student_id / name）"
            )

        grade_map = {"初一": 7, "初二": 8, "初三": 9}

        success_count = 0
        failed_items: List[Dict[str, Any]] = []
        warnings: List[str] = []
        seen_in_file: set = set()

        for offset, row in enumerate(reader):
            line_no = offset + 2  # 1-based, plus header
            if not row or all(not str(cell).strip() for cell in row):
                continue

            record = {
                header[i]: (row[i].strip() if i < len(row) else "")
                for i in range(len(header))
            }

            student_id = record.get("student_id", "")
            name = record.get("name", "")
            raw_grade = record.get("grade", "")
            raw_class = record.get("class", "")

            if not student_id:
                failed_items.append({"row": line_no, "reason": "缺少学号"})
                continue
            if not name:
                failed_items.append({"row": line_no, "reason": "缺少姓名"})
                continue
            if student_id in seen_in_file:
                failed_items.append(
                    {"row": line_no, "reason": f"文件内学号重复：{student_id}"}
                )
                continue

            grade_value: Optional[int] = None
            if raw_grade:
                if raw_grade in grade_map:
                    grade_value = grade_map[raw_grade]
                else:
                    try:
                        parsed = int(raw_grade)
                        if parsed in (7, 8, 9):
                            grade_value = parsed
                        else:
                            raise ValueError
                    except ValueError:
                        failed_items.append({
                            "row": line_no,
                            "reason": f"年级无法识别：{raw_grade}（应为 初一/初二/初三 或 7/8/9）",
                        })
                        continue

            if self.repository.exists_by_student_id(student_id):
                failed_items.append(
                    {"row": line_no, "reason": f"学号已存在：{student_id}"}
                )
                continue

            try:
                self.repository.create({
                    "student_id": student_id,
                    "real_name": name,
                    "grade": grade_value,
                    "password_hash": "default_hash",
                })
            except Exception as exc:  # pragma: no cover - defensive
                failed_items.append(
                    {"row": line_no, "reason": f"写入失败：{exc}"}
                )
                continue

            seen_in_file.add(student_id)
            success_count += 1

            if raw_class:
                warnings.append(
                    f"第 {line_no} 行「班级={raw_class}」未保存："
                    "当前学生表没有班级字段"
                )

        return {
            "success_count": success_count,
            "failed_count": len(failed_items),
            "failed_items": failed_items,
            "warnings": warnings,
        }

    def export_students_csv(
        self,
        grade: Optional[str] = None,
        class_name: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 10000,
    ) -> str:
        """Render the student list as a CSV string (admin download)."""
        import csv
        import io

        items, _ = self.repository.search(
            skip=0,
            limit=limit,
            grade=grade,
            class_name=class_name,
            search=search,
        )

        grade_map_reverse = {7: "初一", 8: "初二", 9: "初三"}
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["学号", "姓名", "年级", "创建时间"])
        for student in items:
            writer.writerow([
                student.student_id,
                student.real_name or "",
                grade_map_reverse.get(student.grade, "") if student.grade else "",
                student.created_at.isoformat() if student.created_at else "",
            ])
        return buffer.getvalue()

