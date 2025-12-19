"""Note 모델 유닛 테스트"""

from __future__ import annotations

from uuid import UUID, uuid4

from app.models.note import Note, NoteStatus, VisibilityType


class TestNoteModel:
    def test_note_creation_with_required_fields(self) -> None:
        owner_id = uuid4()
        note = Note(owner_id=owner_id)

        assert note.owner_id == owner_id

    def test_note_default_values(self) -> None:
        note = Note(owner_id=uuid4())

        assert note.title == ""
        assert note.content_markdown == ""
        assert note.tags == []
        assert note.status == NoteStatus.ACTIVE
        assert note.visibility == VisibilityType.PRIVATE
        assert note.version == 1
        assert note.cursor_pos == 0
        assert note.folder_id is None
        assert note.trashed_at is None

    def test_note_optional_fields(self) -> None:
        owner_id = uuid4()
        folder_id = uuid4()
        note = Note(
            owner_id=owner_id,
            folder_id=folder_id,
            title="Title",
            content_markdown="# Hello",
            tags=["a", "b"],
            status=NoteStatus.TRASHED,
            visibility=VisibilityType.LINK,
            version=3,
            cursor_pos=10,
        )

        assert note.owner_id == owner_id
        assert note.folder_id == folder_id
        assert note.title == "Title"
        assert note.content_markdown == "# Hello"
        assert note.tags == ["a", "b"]
        assert note.status == NoteStatus.TRASHED
        assert note.visibility == VisibilityType.LINK
        assert note.version == 3
        assert note.cursor_pos == 10

    def test_note_has_note_id_field(self) -> None:
        note = Note(owner_id=uuid4())
        assert hasattr(note, "note_id")

    def test_note_has_timestamp_fields(self) -> None:
        note = Note(owner_id=uuid4())
        assert hasattr(note, "created_at")
        assert hasattr(note, "updated_at")

