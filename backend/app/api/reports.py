import csv
from io import StringIO,BytesIO
from datetime import date
from html import escape
from fastapi import APIRouter,Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4,landscape
from app.database.session import get_db
from app.core.security import require,audit
from app.models.entities import User
from app.api.analytics import analytics_data

router=APIRouter(prefix="/reports",tags=["Reports"],dependencies=[Depends(require("teacher","admin"))])


def safe_csv(value):
    if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@","\t","\r")):
        return "'"+value
    return value


def report_data(semester_id:str="",offering_id:str="",department_id:str="",category_id:str="",from_date:date|None=None,to_date:date|None=None,user:User=Depends(require("teacher","admin")),db:Session=Depends(get_db)):
    return analytics_data(db,user,semester_id,offering_id,department_id,category_id,from_date,to_date)


@router.get("/csv")
def export_csv(data=Depends(report_data),user:User=Depends(require("teacher","admin")),db:Session=Depends(get_db)):
    buffer=StringIO();writer=csv.writer(buffer)
    writer.writerow(["Campus Insight - course feedback report"])
    writer.writerow(["Generated",str(data["generated_at"]),"Scope",data["scope"]])
    writer.writerow(["Filters",str(data["filters"])])
    writer.writerow(["Course code","Course","Semester","Teacher","Approved feedback","Average rating / 5"])
    for row in data["courses"]:
        writer.writerow([safe_csv(row[k]) for k in ("code","name","semester","teacher","feedback_count","rating")])
    writer.writerow([]);writer.writerow(["Metric","Value"])
    for key,value in data["metrics"].items():writer.writerow([key,value if value is not None else "Unavailable"])
    writer.writerow(["Methodology",data["methodology"]])
    audit(db,user,"report.csv","report",data["scope"]);db.commit()
    return Response(content="\ufeff"+buffer.getvalue(),media_type="text/csv; charset=utf-8",headers={"Content-Disposition":'attachment; filename="campus-insight-report.csv"'})


@router.get("/pdf")
def export_pdf(data=Depends(report_data),user:User=Depends(require("teacher","admin")),db:Session=Depends(get_db)):
    from pathlib import Path
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    font_path=Path(__file__).resolve().parents[2]/"assets"/"NotoSans-Regular.ttf"
    font="Helvetica"
    if font_path.exists():
        if "NotoSans" not in pdfmetrics.getRegisteredFontNames():pdfmetrics.registerFont(TTFont("NotoSans",str(font_path)))
        font="NotoSans"
    buffer=BytesIO();document=SimpleDocTemplate(buffer,pagesize=landscape(A4),rightMargin=35,leftMargin=35,topMargin=35,bottomMargin=35,title="Campus Insight Feedback Report",author="Campus Insight")
    styles=getSampleStyleSheet()
    for style in styles.byName.values():style.fontName=font
    styles.add(ParagraphStyle("Cell",fontName=font,fontSize=8,leading=11))
    story=[Paragraph("Campus Insight",styles["Title"]),Paragraph("University feedback report",styles["Heading2"]),Paragraph(f"Generated: {data['generated_at'].strftime('%Y-%m-%d %H:%M UTC')} | Scope: {escape(data['scope'])}",styles["Normal"]),Spacer(1,12)]
    filters=", ".join(f"{key}: {value}" for key,value in data["filters"].items() if value)
    if filters:story.extend([Paragraph("Applied filters: "+escape(filters),styles["Normal"]),Spacer(1,10)])
    m=data["metrics"]
    story.extend([Paragraph(f"Approved feedback: {m['total_feedback']} | Average course rating: {m['average_rating'] if m['average_rating'] is not None else 'Unavailable'} / 5 | Student satisfaction: {m['satisfaction'] if m['satisfaction'] is not None else 'Unavailable'}%",styles["Normal"]),Spacer(1,16)])
    rows=[["Code","Course","Semester","Teacher","Feedback","Rating / 5"]]
    for row in data["courses"]:
        rows.append([Paragraph(escape(str(row[key])),styles["Cell"]) for key in ("code","name","semester","teacher","feedback_count","rating")])
    if len(rows)==1:rows.append(["—","No approved feedback in selected scope","—","—","0","—"])
    table=Table(rows,colWidths=[60,220,90,190,70,75],repeatRows=1,hAlign="LEFT")
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#142b4a")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,-1),font),("FONTSIZE",(0,0),(-1,-1),8),("VALIGN",(0,0),(-1,-1),"TOP"),("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f3f6fa")]),("LINEBELOW",(0,0),(-1,-1),.4,colors.HexColor("#dce3ee"))]))
    story.extend([table,Spacer(1,16),Paragraph(escape(data["methodology"]),styles["Normal"]),Spacer(1,8),Paragraph("AI interpretations, where available, describe student perspectives and require human review. Anonymous author identities are omitted.",styles["Normal"])])
    def footer(canvas,document):
        canvas.setFont(font,8);canvas.setFillColor(colors.HexColor("#637188"));canvas.drawString(35,20,"Campus Insight | Institutional feedback report");canvas.drawRightString(806,20,f"Page {document.page}")
    document.build(story,onFirstPage=footer,onLaterPages=footer)
    audit(db,user,"report.pdf","report",data["scope"]);db.commit()
    return Response(buffer.getvalue(),media_type="application/pdf",headers={"Content-Disposition":'attachment; filename="campus-insight-report.pdf"'})
