from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from typing import List
from app.db import get_session
from app.models import Project, ProjectCreate, ProjectRead
from fastapi import HTTPException


router = APIRouter(prefix="/projects", tags=["projects"])

@router.get("/", response_model=List[ProjectRead])
def get_projects(session: Session = Depends(get_session)):
    return session.exec(select(Project)).all()

@router.post("/", response_model=ProjectRead)
def create_project(project: ProjectCreate, session: Session = Depends(get_session)):
    db_project = Project.from_orm(project)
    session.add(db_project)
    session.commit()
    session.refresh(db_project)
    return db_project



# Delete a project (and its transactions)
@router.delete("/{project_id}")
def delete_project(project_id: int, session: Session = Depends(get_session)):
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # delete related transactions
    for tx in project.transactions:
        session.delete(tx)

    # delete project
    session.delete(project)
    session.commit()
    return {"ok": True, "message": f"Deleted project {project_id}"}
