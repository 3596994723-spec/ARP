import json
import logging
import os
import urllib.parse
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db, SessionLocal
from app.models import Report, Citation, ConflictItem, MetricsResult, UploadTask, UploadFile, User
from app.utils.response import success_response
from app.utils.helpers import generate_report_no
from app.routers.auth import get_current_user
from app.exceptions import AppError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/report", tags=["报告"])


def _current_report_ids(db: Session, task_ids) -> dict:
    """同一任务当前有效报告：validity_status=valid + completed 的最新 report_version，最多 1 条。"""
    task_ids = [tid for tid in set(task_ids) if tid is not None]
    if not task_ids:
        return {}
    rows = db.query(Report).filter(
        Report.task_id.in_(task_ids),
        Report.is_deleted == False,
        Report.validity_status == "valid",
        Report.generation_status == "completed",
    ).order_by(
        Report.task_id.asc(),
        Report.report_version.desc(),
        Report.id.desc(),
    ).all()
    current = {}
    for row in rows:
        current.setdefault(row.task_id, row.id)
    return current


def _report_counts(db: Session, report: Report, is_current: bool) -> dict:
    """报告计数：优先生成时快照；失效报告无快照返回 null，禁止固定值兜底。"""
    metadata = (report.report_content or {}).get("metadata") or {}
    if "metric_count" in metadata and "conflict_count" in metadata:
        return {
            "metric_count": metadata["metric_count"],
            "conflict_count": metadata["conflict_count"],
            "counts_source": "snapshot",
        }
    if is_current:
        return {
            "metric_count": db.query(MetricsResult).filter(
                MetricsResult.task_id == report.task_id
            ).count(),
            "conflict_count": db.query(ConflictItem).filter(
                ConflictItem.task_id == report.task_id
            ).count(),
            "counts_source": "live",
        }
    return {
        "metric_count": None,
        "conflict_count": None,
        "counts_source": "unavailable",
    }


def _validity_fields(report: Report, is_current: bool) -> dict:
    return {
        "validity_status": report.validity_status,
        "invalid_reason": report.invalid_reason,
        "invalidated_at": report.invalidated_at.isoformat() if report.invalidated_at else "",
        "superseded_by_report_id": report.superseded_by_report_id,
        "is_current": is_current,
        "read_only": not is_current,
    }


def _file_response_with_chinese_filename(file_path: str, filename: str, media_type: str) -> FileResponse:
    """
    返回支持中文文件名的 FileResponse。
    同时设置 filename（ASCII兼容）和 filename*（RFC 5987 UTF-8编码），
    确保各种浏览器都能正确显示中文文件名。
    """
    # 生成 ASCII 兼容的文件名（用于 filename 参数）
    ascii_filename = filename.encode('ascii', errors='ignore').decode('ascii') or 'report'
    
    response = FileResponse(
        path=file_path,
        filename=ascii_filename,
        media_type=media_type,
    )
    
    # 手动设置 Content-Disposition 头，同时包含 filename 和 filename*
    # RFC 5987 格式：filename*=UTF-8''<percent-encoded-filename>
    encoded_filename = urllib.parse.quote(filename, safe='')
    content_disposition = f"attachment; filename=\"{ascii_filename}\"; filename*=UTF-8''{encoded_filename}"
    response.headers["Content-Disposition"] = content_disposition
    
    return response

DEMO_REPORT_LIST = [
    {
        "report_id": 4001,
        "report_title": "XX科技有限公司2025年度财务分析报告",
        "report_type": "standard",
        "report_type_name": "标准报告",
        "version": 1,
        "report_status": "generated",
        "llm_polished": True,
        "chapter_count": 9,
        "metric_count": 32,
        "conflict_count": 9,
        "total_chapters": 9,
        "total_citations": 45,
        "summary": "XX科技2025年度经营状况良好，营业收入同比增长25%，净利润同比增长32.5%，盈利能力突出，偿债能力稳健。",
        "file_size": 256000,
        "generated_at": "2025-01-15T10:52:00Z",
        "preview_url": "",
        "download_url": "/api/v1/report/4001/download",
    },
    {
        "report_id": 4002,
        "report_title": "XX制造有限公司2024年度详细财务分析报告",
        "report_type": "detailed",
        "report_type_name": "详细报告",
        "version": 1,
        "report_status": "generated",
        "llm_polished": True,
        "chapter_count": 9,
        "metric_count": 28,
        "conflict_count": 5,
        "total_chapters": 9,
        "total_citations": 38,
        "summary": "XX制造2024年度经营稳健，毛利率22%处于行业中等水平，资产负债率60%，偿债能力尚可。",
        "file_size": 312000,
        "generated_at": "2025-02-20T09:35:00Z",
        "preview_url": "",
        "download_url": "/api/v1/report/4002/download",
    },
    {
        "report_id": 4003,
        "report_title": "XX商贸有限公司2024年度标准财务分析报告",
        "report_type": "standard",
        "report_type_name": "标准报告",
        "version": 2,
        "report_status": "generated",
        "llm_polished": True,
        "chapter_count": 9,
        "metric_count": 25,
        "conflict_count": 3,
        "total_chapters": 9,
        "total_citations": 32,
        "summary": "XX商贸2024年度营收稳定，净利润180万元，现金流良好，整体风险可控。",
        "file_size": 198000,
        "generated_at": "2025-03-10T14:20:00Z",
        "preview_url": "",
        "download_url": "/api/v1/report/4003/download",
    },
    {
        "report_id": 4004,
        "report_title": "ABC贸易有限公司2025年Q3财务简报",
        "report_type": "brief",
        "report_type_name": "简版报告",
        "version": 1,
        "report_status": "generating",
        "llm_polished": False,
        "chapter_count": 0,
        "metric_count": 0,
        "conflict_count": 0,
        "total_chapters": 0,
        "total_citations": 0,
        "summary": "报告生成中...",
        "file_size": 0,
        "generated_at": "",
        "preview_url": "",
        "download_url": "",
    }
]

DEMO_CITATIONS = [
    {"citation_id": i+1, "citation_no": f"[{i+1}]", "source_description": f"财务报表数据来源 {i+1}"}
    for i in range(45)
]

DEMO_REPORT_DETAIL = {
    "report_id": 4001,
    "report_title": "XX科技有限公司2025年度财务分析报告",
    "title": "XX科技有限公司2025年度财务分析报告",
    "company_name": "XX科技有限公司",
    "report_type_name": "标准报告",
    "report_period": "2025年度",
    "chapter_count": 9,
    "metric_count": 32,
    "conflict_count": 9,
    "generated_at": "2025-01-15T10:52:00Z",
    "chapters": [
        {
            "chapter_no": "1",
            "chapter_title": "公司基本情况",
            "sections": [
                {
                    "section_no": "1.1",
                    "section_title": "报告期间说明",
                    "paragraphs": [
                        {"content": "本报告基于XX科技有限公司2025年度财务数据编制，涵盖资产负债表、利润表、现金流量表三大财务报表的全面分析[1]。"},
                        {"content": "报告期间为2025年1月1日至2025年12月31日，对比数据为2024年度同期数据。"}
                    ]
                },
                {
                    "section_no": "1.2",
                    "section_title": "公司概况",
                    "paragraphs": [
                        {"content": "XX科技有限公司成立于2018年，属于信息技术服务业，主要从事软件开发和技术服务业务。公司注册资本1000万元，现有员工约200人。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "2",
            "chapter_title": "财务状况总览",
            "sections": [
                {
                    "section_no": "2.1",
                    "section_title": "核心指标速览",
                    "paragraphs": [
                        {"content": "公司2025年度营业收入达3,000万元[20]，同比增长25%[21]，净利润370万元[29]，净利率12.3%，处于行业较高水平。"},
                        {"content": "综合财务健康度评分为78分，评级为“良好”，较上年度提升5分，整体财务状况持续改善。"}
                    ]
                },
                {
                    "section_no": "2.2",
                    "section_title": "资产负债概况",
                    "paragraphs": [
                        {"content": "截至2025年末，公司资产总计1,258万元[10]，负债合计692万元[16]，所有者权益合计566万元[19]，资产负债率55.0%，处于合理区间[40]。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "3",
            "chapter_title": "偿债能力分析",
            "sections": [
                {
                    "section_no": "3.1",
                    "section_title": "短期偿债能力",
                    "paragraphs": [
                        {"content": "流动比率为2.10倍[38]，速动比率为1.45倍[39]，均高于安全线，短期偿债能力充足。货币资金98万元[1]，现金比率0.98倍，现金储备充裕。"},
                        {"content": "流动负债合计383万元[14]，主要为短期借款150万元[11]和应付账款180万元[13]，短期债务结构合理。"}
                    ]
                },
                {
                    "section_no": "3.2",
                    "section_title": "长期偿债能力",
                    "paragraphs": [
                        {"content": "资产负债率55.0%[40]，较去年下降3个百分点，债务结构持续优化。产权比率1.22倍，长期偿债能力稳健。"},
                        {"content": "利息保障倍数4.5倍，利息覆盖能力良好，财务风险可控。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "4",
            "chapter_title": "盈利能力分析",
            "sections": [
                {
                    "section_no": "4.1",
                    "section_title": "盈利水平分析",
                    "paragraphs": [
                        {"content": "净资产收益率(ROE)为18.5%[41]，显著高于行业平均12%，股东回报优秀；总资产收益率(ROA)8.2%[42]，资产利用效率良好。"},
                        {"content": "销售毛利率35.2%[24]，较去年提升2.4个百分点，产品竞争力较强；销售净利率12.3%[43]，盈利质量较高。"}
                    ]
                },
                {
                    "section_no": "4.2",
                    "section_title": "费用控制分析",
                    "paragraphs": [
                        {"content": "期间费用率12.6%，较去年下降0.8个百分点，费用控制效果显著。其中销售费用180万元[23]，管理费用120万元[24]，财务费用45万元[25]。"},
                        {"content": "EBITDA率18.5%，体现核心业务盈利能力强劲，每股收益1.85元，同比增长15.6%。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "5",
            "chapter_title": "营运效率分析",
            "sections": [
                {
                    "section_no": "5.1",
                    "section_title": "应收账款管理",
                    "paragraphs": [
                        {"content": "应收账款周转率8.5次[45]，周转天数42.4天，回款速度较快，应收账款管理良好。应收账款余额280万元[5]，较去年增长28%。"},
                        {"content": "营业收入增长25%，应收账款增长28%，增速略高于收入，需关注信用政策变化。"}
                    ]
                },
                {
                    "section_no": "5.2",
                    "section_title": "存货管理",
                    "paragraphs": [
                        {"content": "存货周转率5.2次[44]，周转天数69.2天，低于行业均值6次，存货周转偏慢[7]，需关注库存管理效率。存货余额320万元[8]。"},
                        {"content": "总资产周转率0.68次，资产运营效率正常，整体营运能力良好。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "6",
            "chapter_title": "成长能力分析",
            "sections": [
                {
                    "section_no": "6.1",
                    "section_title": "收入与利润增长",
                    "paragraphs": [
                        {"content": "营业收入同比增长25.0%，净利润同比增长32.5%，利润增速高于收入增速5个百分点，规模效应逐步显现。"},
                        {"content": "营业利润同比增长28.0%，每股收益同比增长15.6%，成长能力表现优秀。"}
                    ]
                },
                {
                    "section_no": "6.2",
                    "section_title": "资产规模扩张",
                    "paragraphs": [
                        {"content": "总资产同比增长12.0%，资产规模稳步扩张，主要来源于经营积累而非债务融资，增长质量较高。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "7",
            "chapter_title": "现金流分析",
            "sections": [
                {
                    "section_no": "7.1",
                    "section_title": "经营活动现金流",
                    "paragraphs": [
                        {"content": "经营活动现金净流量450万元[34]，经营现金流/净利润=1.22倍，大于1，盈利质量优秀，现金创造能力强。"},
                        {"content": "销售商品收到现金2,850万元[30]，占营业收入的95%，销售回款情况良好。"}
                    ]
                },
                {
                    "section_no": "7.2",
                    "section_title": "自由现金流",
                    "paragraphs": [
                        {"content": "自由现金流280万元，现金流充裕，具备较强的分红能力和再投资能力。"},
                        {"content": "投资活动现金净流量-120万元，主要用于设备更新和技术投入；筹资活动现金净流量-50万元，主要为偿还借款和分红。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "8",
            "chapter_title": "风险提示",
            "sections": [
                {
                    "section_no": "8.1",
                    "section_title": "主要风险点",
                    "paragraphs": [
                        {"content": "1. 存货周转变慢风险：存货周转率5.2次，低于行业均值13.3%，存货周转天数持续上升，需加强库存管理。"},
                        {"content": "2. 会计恒等式不平衡：资产总计与负债+权益总计相差2万元，需核实财务数据准确性[2]。"},
                        {"content": "3. 应收账款增速略快：应收账款增速28%高于收入增速25%，需关注坏账风险和信用政策。"}
                    ]
                },
                {
                    "section_no": "8.2",
                    "section_title": "勾稽关系异常",
                    "paragraphs": [
                        {"content": "净利润与未分配利润存在7万元差异[3]，可能为利润分配所致，建议在报表附注中说明；经营现金流与间接法推算存在差异[6]，需核对补充资料。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "9",
            "chapter_title": "结论与建议",
            "sections": [
                {
                    "section_no": "9.1",
                    "section_title": "综合评价",
                    "paragraphs": [
                        {"content": "XX科技有限公司2025年度整体经营状况良好，财务健康度评级“良好”。公司盈利能力突出，偿债能力稳健，现金流充裕，成长能力较强。"},
                        {"content": "主要优势：ROE显著高于行业平均，毛利率持续提升，经营现金流健康，费用控制良好。"}
                    ]
                },
                {
                    "section_no": "9.2",
                    "section_title": "改进建议",
                    "paragraphs": [
                        {"content": "1. 加强存货管理：优化采购计划，清理滞销库存，设定安全库存预警，提高存货周转效率。"},
                        {"content": "2. 核实财务数据：核查资产负债表平衡问题，确保报表数据准确无误。"},
                        {"content": "3. 优化应收账款管理：加强账龄分析和催收力度，评估客户信用政策，防范坏账风险。"},
                        {"content": "4. 保持稳健增长：在规模扩张的同时，注重资产质量和现金流健康，实现可持续发展。"}
                    ]
                }
            ]
        }
    ],
    "citations": DEMO_CITATIONS
}

DEMO_REPORT_DETAIL_4002 = {
    "report_id": 4002,
    "report_title": "XX制造有限公司2024年度详细财务分析报告",
    "title": "XX制造有限公司2024年度详细财务分析报告",
    "company_name": "XX制造有限公司",
    "report_type_name": "详细报告",
    "report_period": "2024年度",
    "chapter_count": 9,
    "metric_count": 28,
    "conflict_count": 5,
    "generated_at": "2025-02-20T09:35:00Z",
    "chapters": [
        {
            "chapter_no": "1",
            "chapter_title": "公司基本情况",
            "sections": [
                {
                    "section_no": "1.1",
                    "section_title": "报告期间说明",
                    "paragraphs": [
                        {"content": "本报告基于XX制造有限公司2024年度财务数据编制，涵盖资产负债表、利润表、现金流量表三大财务报表的全面分析[1]。"},
                        {"content": "报告期间为2024年1月1日至2024年12月31日，对比数据为2023年度同期数据，数据来源为公司经审计的财务报表。"}
                    ]
                },
                {
                    "section_no": "1.2",
                    "section_title": "公司概况",
                    "paragraphs": [
                        {"content": "XX制造有限公司成立于2015年，属于通用设备制造业，主要从事机械零部件的研发、生产和销售，产品广泛应用于汽车、工程机械等领域[2]。"},
                        {"content": "公司注册资本2000万元，现有员工约350人，拥有多条自动化生产线，2024年度实现营业收入4,500万元，净利润420万元。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "2",
            "chapter_title": "财务状况总览",
            "sections": [
                {
                    "section_no": "2.1",
                    "section_title": "核心指标速览",
                    "paragraphs": [
                        {"content": "公司2024年度营业收入达4,500万元[3]，同比增长12.5%[4]，净利润420万元[5]，净利率9.3%，毛利率22%，处于制造业中等水平。"},
                        {"content": "综合财务健康度评分为72分，评级为“良好”，较上年度提升3分，整体经营状况稳健向好。"}
                    ]
                },
                {
                    "section_no": "2.2",
                    "section_title": "资产负债概况",
                    "paragraphs": [
                        {"content": "截至2024年末，公司资产总计3,200万元[6]，负债合计1,920万元[7]，所有者权益合计1,280万元[8]，资产负债率60.0%[9]。"},
                        {"content": "固定资产占比较高，达1,100万元，占总资产的34.4%，符合制造业重资产的行业特征，产能规模具备一定竞争优势。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "3",
            "chapter_title": "偿债能力分析",
            "sections": [
                {
                    "section_no": "3.1",
                    "section_title": "短期偿债能力",
                    "paragraphs": [
                        {"content": "流动比率为1.65倍[10]，速动比率为1.05倍[11]，略低于制造业平均水平，短期偿债能力尚可但需关注流动性风险。货币资金180万元[12]，现金比率0.23倍。"},
                        {"content": "流动负债合计780万元[13]，主要为短期借款300万元[14]、应付账款280万元[15]和应付职工薪酬95万元，短期债务结构以经营性负债为主。"}
                    ]
                },
                {
                    "section_no": "3.2",
                    "section_title": "长期偿债能力",
                    "paragraphs": [
                        {"content": "资产负债率60.0%[9]，较去年上升2个百分点，主要因设备更新扩建增加了长期借款。产权比率1.50倍，长期偿债压力适中。"},
                        {"content": "利息保障倍数3.8倍，利息覆盖能力尚可，财务费用110万元[16]，占营业收入的2.4%，整体财务风险可控。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "4",
            "chapter_title": "盈利能力分析",
            "sections": [
                {
                    "section_no": "4.1",
                    "section_title": "盈利水平分析",
                    "paragraphs": [
                        {"content": "净资产收益率(ROE)为14.2%[17]，略高于行业平均12%，股东回报良好；总资产收益率(ROA)6.5%[18]，资产利用效率处于行业中等水平。"},
                        {"content": "销售毛利率22.0%[19]，较去年下降1.2个百分点，主要受原材料价格上涨影响；销售净利率9.3%[20]，盈利质量一般。"}
                    ]
                },
                {
                    "section_no": "4.2",
                    "section_title": "费用控制分析",
                    "paragraphs": [
                        {"content": "期间费用率10.2%，较去年下降0.5个百分点，费用控制效果较好。其中销售费用180万元[21]，管理费用150万元[22]，财务费用110万元[16]。"},
                        {"content": "EBITDA率14.5%，核心业务盈利能力稳定，成本费用利润率10.8%，每投入100元费用可产生10.8元利润。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "5",
            "chapter_title": "营运效率分析",
            "sections": [
                {
                    "section_no": "5.1",
                    "section_title": "应收账款管理",
                    "paragraphs": [
                        {"content": "应收账款周转率5.8次[23]，周转天数62.1天，回款速度偏慢，应收账款管理有待加强。应收账款余额680万元[24]，较去年增长18%。"},
                        {"content": "营业收入增长12.5%，应收账款增长18%，增速显著高于收入增速，反映出公司为扩大销售放宽了信用政策，需关注坏账风险。"}
                    ]
                },
                {
                    "section_no": "5.2",
                    "section_title": "存货管理",
                    "paragraphs": [
                        {"content": "存货周转率4.2次[25]，周转天数85.7天，低于行业均值5次，存货周转偏慢[26]，存货积压风险较高。存货余额520万元[27]，占流动资产的30%。"},
                        {"content": "固定资产周转率4.1次[28]，设备利用效率尚可，产能利用率约75%，仍有提升空间。总资产周转率1.41次，整体营运效率中等。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "6",
            "chapter_title": "成长能力分析",
            "sections": [
                {
                    "section_no": "6.1",
                    "section_title": "收入与利润增长",
                    "paragraphs": [
                        {"content": "营业收入同比增长12.5%，净利润同比增长8.2%，利润增速低于收入增速4.3个百分点，主要受毛利率下滑影响，规模效应尚未充分体现。"},
                        {"content": "营业利润同比增长9.5%，利润总额同比增长8.8%，成长性处于制造业中等水平，增长质量有待提升。"}
                    ]
                },
                {
                    "section_no": "6.2",
                    "section_title": "资产规模扩张",
                    "paragraphs": [
                        {"content": "总资产同比增长15.0%，资产规模扩张较快，主要来源于固定资产投资和长期借款增加，外延式增长特征明显。"},
                        {"content": "净资产同比增长10.5%，自有资本积累稳步推进，资本保值增值率110.5%，股东权益持续增加。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "7",
            "chapter_title": "现金流分析",
            "sections": [
                {
                    "section_no": "7.1",
                    "section_title": "经营活动现金流",
                    "paragraphs": [
                        {"content": "经营活动现金净流量380万元[29]，经营现金流/净利润=0.90倍，小于1，盈利质量一般，部分利润以应收账款形式存在，现金创造能力有待提升。"},
                        {"content": "销售商品收到现金4,120万元[30]，占营业收入的91.6%，销售回款情况一般，应收账款占用了较多营运资金。"}
                    ]
                },
                {
                    "section_no": "7.2",
                    "section_title": "投资与筹资现金流",
                    "paragraphs": [
                        {"content": "投资活动现金净流量-450万元[31]，主要用于生产线扩建和设备更新，资本支出较大，体现了公司扩大产能的战略投入。"},
                        {"content": "筹资活动现金净流量320万元[32]，主要为新增长期借款，以支撑产能扩张。期末现金及现金等价物余额180万元，现金流基本平衡。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "8",
            "chapter_title": "风险提示",
            "sections": [
                {
                    "section_no": "8.1",
                    "section_title": "主要风险点",
                    "paragraphs": [
                        {"content": "1. 存货周转偏慢风险：存货周转率4.2次，低于行业均值16%，周转天数达85.7天，产成品库存积压明显，需加强生产计划与市场需求的匹配。"},
                        {"content": "2. 应收账款回收风险：应收账款增速18%高于收入增速12.5%，周转天数62天，下游客户回款周期拉长，坏账风险上升。"},
                        {"content": "3. 毛利率下滑风险：受原材料价格上涨和市场竞争加剧影响，毛利率同比下降1.2个百分点，盈利空间受到挤压。"}
                    ]
                },
                {
                    "section_no": "8.2",
                    "section_title": "勾稽关系异常",
                    "paragraphs": [
                        {"content": "存货与营业成本勾稽存在差异[33]，期末存货较期初增加80万元，但营业成本结转比例与产量数据不完全匹配，建议核实存货计价方法的一致性。"},
                        {"content": "固定资产折旧与现金流量表补充资料存在5万元差异[34]，可能为折旧政策调整所致，建议在报表附注中予以说明。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "9",
            "chapter_title": "结论与建议",
            "sections": [
                {
                    "section_no": "9.1",
                    "section_title": "综合评价",
                    "paragraphs": [
                        {"content": "XX制造有限公司2024年度整体经营稳健，财务健康度评级“良好”。公司营收稳步增长，产能持续扩张，在行业中具备一定的规模优势和技术积累。"},
                        {"content": "主要优势：产能规模较大，客户资源稳定，费用控制良好，资产扩张有序。主要不足：存货周转偏慢，应收账款回收周期长，毛利率有所下滑。"}
                    ]
                },
                {
                    "section_no": "9.2",
                    "section_title": "改进建议",
                    "paragraphs": [
                        {"content": "1. 优化存货管理：推行精益生产，建立以销定产机制，清理呆滞库存，设定库存预警线，将存货周转率提升至行业平均5次以上。"},
                        {"content": "2. 加强应收账款管理：完善客户信用评级体系，缩短账期，加大催收力度，将应收账款周转天数控制在50天以内。"},
                        {"content": "3. 提升毛利率水平：加强供应链管理，推进集中采购降低原材料成本，同时优化产品结构，提高高附加值产品占比。"},
                        {"content": "4. 合理控制债务规模：在产能扩张的同时，注意优化资本结构，避免财务费用过快增长，保持偿债能力稳健。"}
                    ]
                }
            ]
        }
    ],
    "citations": DEMO_CITATIONS[:38]
}

DEMO_REPORT_DETAIL_4003 = {
    "report_id": 4003,
    "report_title": "XX商贸有限公司2024年度标准财务分析报告",
    "title": "XX商贸有限公司2024年度标准财务分析报告",
    "company_name": "XX商贸有限公司",
    "report_type_name": "标准报告",
    "report_period": "2024年度",
    "chapter_count": 9,
    "metric_count": 25,
    "conflict_count": 3,
    "generated_at": "2025-03-10T14:20:00Z",
    "chapters": [
        {
            "chapter_no": "1",
            "chapter_title": "公司基本情况",
            "sections": [
                {
                    "section_no": "1.1",
                    "section_title": "报告期间说明",
                    "paragraphs": [
                        {"content": "本报告基于XX商贸有限公司2024年度财务数据编制，涵盖资产负债表、利润表、现金流量表三大财务报表的全面分析[1]。"},
                        {"content": "报告期间为2024年1月1日至2024年12月31日，对比数据为2023年度同期数据，分析口径与商贸行业惯例保持一致。"}
                    ]
                },
                {
                    "section_no": "1.2",
                    "section_title": "公司概况",
                    "paragraphs": [
                        {"content": "XX商贸有限公司成立于2019年，属于批发零售业，主要从事日用百货、家用电器等商品的批发与零售业务，拥有3家直营门店和稳定的分销渠道[2]。"},
                        {"content": "公司注册资本500万元，现有员工约80人，2024年度实现营业收入2,800万元，净利润180万元，在区域商贸企业中处于中等规模。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "2",
            "chapter_title": "财务状况总览",
            "sections": [
                {
                    "section_no": "2.1",
                    "section_title": "核心指标速览",
                    "paragraphs": [
                        {"content": "公司2024年度营业收入2,800万元[3]，同比增长8.5%[4]，净利润180万元[5]，净利率6.4%，毛利率18%，处于商贸行业合理区间。"},
                        {"content": "综合财务健康度评分为75分，评级为“良好”，较上年度提升2分，整体财务状况稳健，现金流状况良好。"}
                    ]
                },
                {
                    "section_no": "2.2",
                    "section_title": "资产负债概况",
                    "paragraphs": [
                        {"content": "截至2024年末，公司资产总计1,200万元[6]，负债合计576万元[7]，所有者权益合计624万元[8]，资产负债率48.0%[9]，低于行业平均水平。"},
                        {"content": "流动资产占比高达82%，其中存货和应收账款合计占流动资产的70%，符合商贸企业轻资产、高周转的经营特点。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "3",
            "chapter_title": "偿债能力分析",
            "sections": [
                {
                    "section_no": "3.1",
                    "section_title": "短期偿债能力",
                    "paragraphs": [
                        {"content": "流动比率为2.35倍[10]，速动比率为1.60倍[11]，均高于安全线，短期偿债能力较强。货币资金220万元[12]，现金比率0.65倍，现金储备充裕。"},
                        {"content": "流动负债合计420万元[13]，主要为应付账款250万元[14]和短期借款100万元[15]，经营性负债占比较高，债务成本较低。"}
                    ]
                },
                {
                    "section_no": "3.2",
                    "section_title": "长期偿债能力",
                    "paragraphs": [
                        {"content": "资产负债率48.0%[9]，较去年下降3个百分点，债务结构持续优化。产权比率0.92倍，小于1，长期偿债能力稳健。"},
                        {"content": "利息保障倍数5.2倍，利息覆盖能力良好，财务费用35万元[16]，占营业收入的1.25%，财务负担较轻。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "4",
            "chapter_title": "盈利能力分析",
            "sections": [
                {
                    "section_no": "4.1",
                    "section_title": "盈利水平分析",
                    "paragraphs": [
                        {"content": "净资产收益率(ROE)为12.8%[17]，达到行业平均水平，股东回报稳定；总资产收益率(ROA)5.6%[18]，资产利用效率良好。"},
                        {"content": "销售毛利率18.0%[19]，较去年提升0.5个百分点，主要得益于采购渠道优化和商品结构调整；销售净利率6.4%[20]，盈利质量尚可。"}
                    ]
                },
                {
                    "section_no": "4.2",
                    "section_title": "费用控制分析",
                    "paragraphs": [
                        {"content": "期间费用率9.8%，较去年下降0.3个百分点，费用控制成效明显。其中销售费用120万元[21]，管理费用85万元[22]，财务费用35万元[16]。"},
                        {"content": "成本费用利润率6.9%，每投入100元费用可产生6.9元利润，费用产出比处于行业中等水平，仍有提升空间。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "5",
            "chapter_title": "营运效率分析",
            "sections": [
                {
                    "section_no": "5.1",
                    "section_title": "应收账款管理",
                    "paragraphs": [
                        {"content": "应收账款周转率10.5次[23]，周转天数34.3天，回款速度较快，应收账款管理良好。应收账款余额240万元[24]，较去年增长10%。"},
                        {"content": "营业收入增长8.5%，应收账款增长10%，增速基本匹配，信用政策保持稳定，批发客户账期控制在30-45天，风险可控。"}
                    ]
                },
                {
                    "section_no": "5.2",
                    "section_title": "存货管理",
                    "paragraphs": [
                        {"content": "存货周转率7.2次[25]，周转天数50.0天，高于行业均值6次，存货周转效率良好[26]，库存管理水平较高。存货余额320万元[27]，占流动资产的32.5%。"},
                        {"content": "流动资产周转率2.84次，营运资金周转效率高，总资产周转率2.33次，资产运营效率良好，体现了商贸业高周转的经营特征。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "6",
            "chapter_title": "成长能力分析",
            "sections": [
                {
                    "section_no": "6.1",
                    "section_title": "收入与利润增长",
                    "paragraphs": [
                        {"content": "营业收入同比增长8.5%，净利润同比增长12.5%，利润增速高于收入增速4个百分点，主要得益于毛利率提升和费用管控，增长质量较好。"},
                        {"content": "营业利润同比增长11.0%，利润总额同比增长10.8%，成长性处于商贸行业中等偏上水平，增长趋势稳定。"}
                    ]
                },
                {
                    "section_no": "6.2",
                    "section_title": "资产规模扩张",
                    "paragraphs": [
                        {"content": "总资产同比增长6.5%，资产规模稳步增长，主要来源于经营积累，内生增长特征明显，扩张节奏稳健。"},
                        {"content": "净资产同比增长9.2%，自有资本积累速度快于总资产增速，资本结构持续优化，抗风险能力逐步增强。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "7",
            "chapter_title": "现金流分析",
            "sections": [
                {
                    "section_no": "7.1",
                    "section_title": "经营活动现金流",
                    "paragraphs": [
                        {"content": "经营活动现金净流量260万元[28]，经营现金流/净利润=1.44倍，大于1，盈利质量优秀，现金创造能力强，是商贸企业的典型特征。"},
                        {"content": "销售商品收到现金2,680万元[29]，占营业收入的95.7%，销售回款情况良好，零售业务以现金结算为主，批发业务回款及时。"}
                    ]
                },
                {
                    "section_no": "7.2",
                    "section_title": "自由现金流",
                    "paragraphs": [
                        {"content": "自由现金流210万元，现金流充裕，具备较强的分红能力和渠道扩张能力，资金链健康。"},
                        {"content": "投资活动现金净流量-50万元[30]，主要用于门店装修和信息系统升级；筹资活动现金净流量-30万元[31]，主要为偿还短期借款和股东分红。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "8",
            "chapter_title": "风险提示",
            "sections": [
                {
                    "section_no": "8.1",
                    "section_title": "主要风险点",
                    "paragraphs": [
                        {"content": "1. 行业竞争加剧风险：商贸业进入门槛较低，市场竞争激烈，线上电商对线下实体渠道冲击持续，可能影响公司营收增速和毛利率水平。"},
                        {"content": "2. 存货跌价风险：公司存货余额320万元，占比较高，若商品滞销或价格大幅波动，可能产生存货跌价损失，影响利润表现。"},
                        {"content": "3. 供应商集中度风险：公司前五大供应商采购占比达55%，供应商集中度较高，若核心供应商合作关系发生变化，可能影响货源稳定性。"}
                    ]
                },
                {
                    "section_no": "8.2",
                    "section_title": "勾稽关系异常",
                    "paragraphs": [
                        {"content": "销售费用与营业收入变动趋势略有差异[32]，销售费用同比增长5%低于营收增速8.5%，需关注费用计提的完整性和销售推广力度是否充足。"},
                        {"content": "存货跌价准备与存货规模的比例较上年下降0.3个百分点，需结合存货库龄结构核实跌价准备计提的充分性，确保存货账面价值真实反映可变现净值。"}
                    ]
                }
            ]
        },
        {
            "chapter_no": "9",
            "chapter_title": "结论与建议",
            "sections": [
                {
                    "section_no": "9.1",
                    "section_title": "综合评价",
                    "paragraphs": [
                        {"content": "XX商贸有限公司2024年度整体经营稳健，财务健康度评级“良好”。公司偿债能力较强，现金流充裕，营运效率较高，财务结构稳健。"},
                        {"content": "主要优势：资产负债率低，流动比率高，现金流健康，存货周转效率好，费用控制有效。主要不足：规模偏小，盈利水平一般，面临电商竞争压力。"}
                    ]
                },
                {
                    "section_no": "9.2",
                    "section_title": "改进建议",
                    "paragraphs": [
                        {"content": "1. 拓展销售渠道：积极布局线上业务，发展O2O模式，扩大客户群体，提升市场份额，实现线上线下融合发展。"},
                        {"content": "2. 优化商品结构：加大高毛利品类占比，淘汰滞销商品，加强品类管理和供应链协同，持续提升毛利率水平。"},
                        {"content": "3. 加强存货管理：引入精细化库存管理系统，建立滞销商品预警机制，加快库存周转，降低存货跌价风险。"},
                        {"content": "4. 分散供应商风险：适度增加优质供应商数量，降低对单一供应商的依赖，提高供应链的稳定性和议价能力。"}
                    ]
                }
            ]
        }
    ],
    "citations": DEMO_CITATIONS[:32]
}


DEMO_REPORT_DETAIL_MAP = {
    4001: DEMO_REPORT_DETAIL,
    4002: DEMO_REPORT_DETAIL_4002,
    4003: DEMO_REPORT_DETAIL_4003,
    4004: {
        "report_id": 4004,
        "report_title": "ABC贸易有限公司2025年Q3财务简报",
        "title": "ABC贸易有限公司2025年Q3财务简报",
        "company_name": "ABC贸易有限公司",
        "report_type_name": "简版报告",
        "report_period": "2025年Q3",
        "chapter_count": 0,
        "metric_count": 0,
        "conflict_count": 0,
        "generated_at": "",
        "chapters": [],
        "citations": [],
        "generating": True
    }
}


@router.get("")
async def list_reports(
    page: int = 1,
    page_size: int = 20,
    status: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 通过 JOIN UploadTask 按当前用户过滤报告
    query = db.query(Report).join(
        UploadTask, Report.task_id == UploadTask.id
    ).filter(
        Report.is_deleted == False,
        UploadTask.user_id == current_user.id
    )

    # 状态筛选：前端 status -> 数据库 generation_status
    # generated -> completed
    # generating -> generating
    # draft -> draft
    # all 或 None -> 不筛选
    status_map_filter = {
        "generated": "completed",
        "generating": "generating",
        "draft": "draft",
    }
    if status and status != "all" and status in status_map_filter:
        query = query.filter(Report.generation_status == status_map_filter[status])

    total = query.count()
    reports = query.order_by(Report.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    
    if not reports:
        return success_response({
            "items": [],
            "total": 0,
            "page": page,
            "page_size": page_size,
            "total_pages": 0,
            "message": "暂无报告数据，请先上传文件并生成报告"
        })
    
    items = []
    type_names = {"standard": "标准报告", "detailed": "详细报告", "brief": "简版报告"}
    status_map = {"completed": "generated", "generating": "generating", "failed": "failed"}
    current_ids = _current_report_ids(db, [r.task_id for r in reports])

    for r in reports:
        is_current = current_ids.get(r.task_id) == r.id
        counts = _report_counts(db, r, is_current)
        # 获取关联任务信息
        task = db.query(UploadTask).filter(UploadTask.id == r.task_id).first()
        # 获取源文件名
        source_file = db.query(UploadFile).filter(
            UploadFile.task_id == r.task_id,
            UploadFile.is_deleted == False
        ).order_by(UploadFile.created_at.asc()).first()
        
        items.append({
            "report_id": r.id,
            "report_title": r.report_title,
            "report_type": r.report_type,
            "report_type_name": type_names.get(r.report_type, r.report_type),
            "version": r.report_version,
            "report_status": status_map.get(r.generation_status, r.generation_status),
            "llm_polished": r.is_llm_polished,
            "chapter_count": 9 if r.generation_status == "completed" else 0,
            "metric_count": counts["metric_count"],
            "conflict_count": counts["conflict_count"],
            "counts_source": counts["counts_source"],
            "total_chapters": 9 if r.generation_status == "completed" else 0,
            "total_citations": r.total_citations or 0,
            "summary": r.report_summary,
            "file_size": r.file_size or 0,
            "generated_at": r.generated_at.isoformat() if r.generated_at else "",
            # 预览路由尚未实现，不返回无效地址
            "preview_url": "",
            "download_url": f"/api/v1/report/{r.id}/download",
            # 新增：项目关键识别信息
            "company_name": task.company_name if task else "",
            "report_period": task.report_period if task else "",
            "task_id": r.task_id,
            "source_filename": source_file.original_filename if source_file else "",
            **_validity_fields(r, is_current),
        })
    
    return success_response({
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size
    })

@router.get("/{report_id}")
async def get_report(report_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # 通过 JOIN UploadTask 验证报告归属当前用户
    report = db.query(Report).join(
        UploadTask, Report.task_id == UploadTask.id
    ).filter(
        Report.id == report_id,
        Report.is_deleted == False,
        UploadTask.user_id == current_user.id
    ).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")
    
    citations = db.query(Citation).filter(Citation.report_id == report.id).all()
    
    citations_data = []
    for c in citations:
        citations_data.append({
            "citation_id": c.id,
            "citation_no": c.citation_no,
            "source_description": c.context_text
        })
    
    task = report.task
    current_ids = _current_report_ids(db, [report.task_id])
    is_current = current_ids.get(report.task_id) == report.id
    counts = _report_counts(db, report, is_current)
    validity = _validity_fields(report, is_current)

    if report.generation_status == "generating":
        return success_response({
            "report_id": report.id,
            "report_title": report.report_title,
            "title": report.report_title,
            "company_name": task.company_name if task else "",
            "report_type_name": "简版报告",
            "report_period": task.report_period if task else "",
            "chapter_count": 0,
            "metric_count": counts["metric_count"],
            "conflict_count": counts["conflict_count"],
            "counts_source": counts["counts_source"],
            "generated_at": "",
            "chapters": [],
            "citations": [],
            "generating": True,
            **validity,
        })
    
    type_names = {
        "standard": "标准报告",
        "detailed": "详细报告",
        "brief": "简版报告",
    }
    
    # 如果 report 有 report_content，优先使用真实数据
    if report.report_content and report.generation_status == "completed":
        chapters = report.report_content.get("chapters", [])
        chapter_count = len(chapters)
        
        detail = {
            "report_id": report.id,
            "report_title": report.report_title,
            "title": report.report_title,
            "company_name": task.company_name if task else "",
            "report_type_name": type_names.get(report.report_type, report.report_type),
            "report_period": task.report_period if task else "",
            "chapter_count": chapter_count,
            "metric_count": counts["metric_count"],
            "conflict_count": counts["conflict_count"],
            "counts_source": counts["counts_source"],
            "generated_at": report.generated_at.isoformat() if report.generated_at else "",
            "chapters": chapters,
            "citations": citations_data,
            "report_summary": report.report_summary,
            "total_words": report.total_words,
            "quality_score": report.quality_score,
            "is_llm_polished": report.is_llm_polished,
            "llm_model_used": report.llm_model_used,
            "metadata": report.report_content.get("metadata", {}) if report.report_content else {},
            **validity,
        }
        return success_response(detail)
    
    # DB有记录但没有完整内容，返回空内容提示
    return success_response({
        "report_id": report.id,
        "report_title": report.report_title,
        "title": report.report_title,
        "company_name": task.company_name if task else "",
        "report_type_name": type_names.get(report.report_type, report.report_type),
        "report_period": task.report_period if task else "",
        "chapter_count": 0,
        "metric_count": counts["metric_count"],
        "conflict_count": counts["conflict_count"],
        "counts_source": counts["counts_source"],
        "generated_at": report.generated_at.isoformat() if report.generated_at else "",
        "chapters": [],
        "citations": citations_data,
        "message": "报告内容尚未生成，请先完成文件分析",
        **validity,
    })

@router.patch("/{report_id}")
async def update_report_title(
    report_id: int,
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新报告名称"""
    report = db.query(Report).join(
        UploadTask, Report.task_id == UploadTask.id
    ).filter(
        Report.id == report_id,
        Report.is_deleted == False,
        UploadTask.user_id == current_user.id
    ).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")
    
    new_title = body.get("report_title", "").strip()
    if not new_title:
        raise HTTPException(status_code=400, detail="报告名称不能为空")
    if len(new_title) > 300:
        raise HTTPException(status_code=400, detail="报告名称不能超过300字")
    
    report.report_title = new_title
    db.commit()
    
    return success_response({
        "report_id": report.id,
        "report_title": report.report_title,
        "message": "报告名称已更新"
    })


@router.post("/tasks/{task_id}/generate")
async def generate_report(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 冲突待确认期间拒绝生成：沿用统一错误封装（4005 -> HTTP 409）
    unresolved_conflict = db.query(ConflictItem).filter(
        ConflictItem.task_id == task_id,
        ConflictItem.conflict_type == "duplicate_statement_type",
        ConflictItem.is_resolved == False,
    ).first()
    if task.current_stage == "awaiting_confirmation" or unresolved_conflict:
        raise AppError(
            4005,
            message="存在待确认的同类型报表冲突，请先删除重复文件并重新处理后再生成报告",
            detail=f"task_id={task_id}, current_stage={task.current_stage}",
        )

    # 检查是否已有生成完成且仍然有效的报告
    existing_report = db.query(Report).filter(
        Report.task_id == task_id,
        Report.is_deleted == False,
        Report.generation_status == "completed",
        Report.validity_status == "valid",
    ).order_by(Report.report_version.desc(), Report.created_at.desc()).first()
    
    if existing_report:
        return success_response({
            "task_id": task_id,
            "report_id": existing_report.id,
            "status": "completed",
            "message": "报告已生成"
        })
    
    # 检查是否有正在生成中的报告
    generating_report = db.query(Report).filter(
        Report.task_id == task_id,
        Report.is_deleted == False,
        Report.generation_status == "generating"
    ).first()
    
    if generating_report:
        return success_response({
            "task_id": task_id,
            "report_id": generating_report.id,
            "status": "generating",
            "message": "报告正在生成中"
        })
    
    # 检查任务状态，只有完成解析和分析的任务才能生成报告
    if task.task_status != "completed":
        return success_response({
            "task_id": task_id,
            "status": "error",
            "message": "请先完成文件上传和解析"
        })
    
    # 任务已完成但没有报告，尝试调用真实分析服务生成
    try:
        from app.services.analysis_service import AnalysisService
        import asyncio
        
        # 获取源文件名，用于生成默认报告名称
        source_file = db.query(UploadFile).filter(
            UploadFile.task_id == task_id,
            UploadFile.is_deleted == False
        ).order_by(UploadFile.created_at.asc()).first()
        
        # 默认报告名称：优先使用源文件名（去掉扩展名），否则使用公司名+期间
        if source_file and source_file.original_filename:
            base_name = source_file.original_filename.rsplit('.', 1)[0]
            default_title = f"{base_name} - 财务分析报告"
        else:
            default_title = f"{task.company_name or '企业'}{task.report_period or ''}财务分析报告"
        
        # 创建一个generating状态的报告记录（版本号接续历史）
        max_version = db.query(func.max(Report.report_version)).filter(
            Report.task_id == task_id
        ).scalar() or 0
        report = Report(
            task_id=task_id,
            report_no=generate_report_no(),
            report_title=default_title,
            report_version=max_version + 1,
            report_type="standard",
            generation_status="generating",
            validity_status="valid",
            is_llm_polished=False,
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        
        def run_analysis():
            service = AnalysisService(db=None)
            # 获取任务关联的文件路径
            with SessionLocal() as thread_db:
                file_obj = thread_db.query(UploadFile).filter(
                    UploadFile.task_id == task_id,
                    UploadFile.is_deleted == False
                ).first()
                if file_obj:
                    return service.start_analysis(
                        task_id=task_id,
                        file_path=file_obj.file_path,
                        report_type="standard",
                    )
            return None
        
        asyncio.create_task(asyncio.to_thread(run_analysis))
        
        return success_response({
            "task_id": task_id,
            "report_id": report.id,
            "status": "generating",
            "message": "报告正在生成中"
        })
    except Exception as e:
        # 如果无法调用真实服务，返回提示
        return success_response({
            "task_id": task_id,
            "status": "error",
            "message": "请先完成文件上传和解析"
        })


@router.delete("/{report_id}")
async def delete_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    软删除财务报告（设置 is_deleted=True）
    """
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.is_deleted == False
    ).first()

    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")

    # 验证权限：报告关联的任务属于当前用户
    task = db.query(UploadTask).filter(
        UploadTask.id == report.task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=403, detail="无权限删除该报告")

    report.is_deleted = True
    db.commit()

    logger.info(f"[Report] 用户 {current_user.id} 删除报告 {report_id}")

    return success_response({
        "report_id": report_id,
        "deleted": True,
        "message": "报告删除成功"
    })


import os
import json
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional


class ExportReportRequest(BaseModel):
    format: str = "docx"
    include_citations: bool = True
    include_conflicts: bool = True

@router.post("/compare/export")
async def export_compare_reports(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """导出多期对比报告为 Excel"""
    import io
    import csv
    from fastapi.responses import StreamingResponse
    
    report_ids = body.get("report_ids", [])
    export_format = body.get("format", "xlsx")
    
    if not report_ids or len(report_ids) < 2:
        raise HTTPException(status_code=400, detail="请至少选择2份报告进行对比")
    
    if len(report_ids) > 4:
        raise HTTPException(status_code=400, detail="最多只能选择4份报告进行对比")
    
    reports = db.query(Report).join(
        UploadTask, Report.task_id == UploadTask.id
    ).filter(
        Report.id.in_(report_ids),
        Report.is_deleted == False,
        Report.generation_status == "completed",
        UploadTask.user_id == current_user.id
    ).all()
    
    if len(reports) < 2:
        raise HTTPException(status_code=400, detail="有效的报告数量不足2份")
    
    task_ids = [r.task_id for r in reports]
    
    all_metrics = db.query(MetricsResult).filter(
        MetricsResult.task_id.in_(task_ids),
        MetricsResult.calculation_status == "success"
    ).all()
    
    # 构建指标数据
    metric_map = {}
    for m in all_metrics:
        if m.metric_code not in metric_map:
            metric_map[m.metric_code] = {
                "name": m.metric_name,
                "category": m.metric_category,
                "unit": m.metric_unit,
                "values": {},
            }
        report = next((r for r in reports if r.task_id == m.task_id), None)
        if report:
            period_key = str(report.id)
            metric_map[m.metric_code]["values"][period_key] = m.metric_value or 0
    
    # 构建报告信息列表
    report_info_list = []
    for r in reports:
        task = r.task
        report_info_list.append({
            "id": str(r.id),
            "name": r.report_title,
            "period": task.report_period if task else "",
            "year": task.report_period[:4] if task and task.report_period and len(task.report_period) >= 4 else 0,
            "company": task.company_name if task else "",
        })
    
    report_info_list.sort(key=lambda x: x["year"], reverse=True)
    sorted_report_ids = [r["id"] for r in report_info_list]
    
    # 构建导出数据
    metrics_result = []
    for code, data in metric_map.items():
        changes = {}
        for i in range(len(sorted_report_ids) - 1):
            current_id = sorted_report_ids[i]
            prev_id = sorted_report_ids[i + 1]
            current_val = data["values"].get(current_id, 0)
            prev_val = data["values"].get(prev_id, 0)
            
            if prev_val != 0:
                change_value = current_val - prev_val
                change_percentage = (change_value / abs(prev_val)) * 100
                if change_value > 0:
                    trend = "上升"
                elif change_value < 0:
                    trend = "下降"
                else:
                    trend = "持平"
            else:
                change_value = current_val
                change_percentage = 100 if current_val > 0 else 0
                trend = "上升" if current_val > 0 else "持平"
            
            changes[current_id] = {
                "value": round(change_value, 2),
                "percentage": round(change_percentage, 2),
                "trend": trend
            }
        
        metrics_result.append({
            "code": code,
            "name": data["name"],
            "category": data["category"],
            "unit": data["unit"],
            "values": data["values"],
            "changes": changes,
        })
    
    metrics_result.sort(key=lambda x: (x["category"], x["name"]))
    
    # 生成文件名
    first_report = report_info_list[0] if report_info_list else None
    last_report = report_info_list[-1] if report_info_list else None
    if first_report and last_report:
        filename = f"多期对比报告_{first_report.get('period', '')}_{last_report.get('period', '')}"
    else:
        filename = "多期对比报告"
    
    # 生成 Excel 文件
    try:
        import openpyxl
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "指标对比"
        
        # 标题样式
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # 写入表头
        headers = ["指标名称", "指标类别", "单位"]
        for r in report_info_list:
            headers.append(r.get("period", r.get("name", "")))
        if len(report_info_list) >= 2:
            headers.append(f"同比变动({report_info_list[0].get('period', '本期')})")
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        # 写入数据
        for row_idx, metric in enumerate(metrics_result, 2):
            ws.cell(row=row_idx, column=1, value=metric["name"]).border = thin_border
            ws.cell(row=row_idx, column=2, value=metric["category"]).border = thin_border
            ws.cell(row=row_idx, column=3, value=metric["unit"]).border = thin_border
            
            for col_idx, r in enumerate(report_info_list, 4):
                val = metric["values"].get(r["id"], 0)
                cell = ws.cell(row=row_idx, column=col_idx, value=round(val, 2) if val else 0)
                cell.border = thin_border
                cell.alignment = Alignment(horizontal="right")
            
            if len(report_info_list) >= 2:
                latest_id = sorted_report_ids[0]
                change = metric["changes"].get(latest_id, {})
                change_text = f"{change.get('trend', '')} {change.get('percentage', 0):.2f}%"
                cell = ws.cell(row=row_idx, column=len(headers), value=change_text)
                cell.border = thin_border
                cell.alignment = Alignment(horizontal="center")
        
        # 调整列宽
        ws.column_dimensions['A'].width = 25
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 10
        for i in range(4, len(headers) + 1):
            ws.column_dimensions[chr(64 + i)].width = 18
        
        # 保存到内存
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        encoded_filename = urllib.parse.quote(f"{filename}.xlsx", safe='')
        headers_dict = {
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
        }
        
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers=headers_dict
        )
        
    except ImportError:
        # 如果没有 openpyxl，使用 CSV 格式
        output = io.StringIO()
        writer = csv.writer(output)
        
        # 写入表头
        headers = ["指标名称", "指标类别", "单位"]
        for r in report_info_list:
            headers.append(r.get("period", r.get("name", "")))
        if len(report_info_list) >= 2:
            headers.append(f"同比变动({report_info_list[0].get('period', '本期')})")
        writer.writerow(headers)
        
        # 写入数据
        for metric in metrics_result:
            row = [metric["name"], metric["category"], metric["unit"]]
            for r in report_info_list:
                val = metric["values"].get(r["id"], 0)
                row.append(round(val, 2) if val else 0)
            if len(report_info_list) >= 2:
                latest_id = sorted_report_ids[0]
                change = metric["changes"].get(latest_id, {})
                row.append(f"{change.get('trend', '')} {change.get('percentage', 0):.2f}%")
            writer.writerow(row)
        
        output.seek(0)
        encoded_filename = urllib.parse.quote(f"{filename}.csv", safe='')
        headers_dict = {
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
        }
        
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv; charset=utf-8",
            headers=headers_dict
        )
@router.post("/{report_id}/export")
async def export_report(
    report_id: int,
    request: ExportReportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """导出报告为 PDF 或 Word 格式"""
    
    if request.format not in ["pdf", "docx"]:
        raise HTTPException(status_code=400, detail="不支持的导出格式，仅支持 pdf 和 docx")
    
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.is_deleted == False
    ).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")
    
    # 验证权限
    task = db.query(UploadTask).filter(
        UploadTask.id == report.task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=403, detail="无权限导出该报告")
    
    if report.generation_status != "completed":
        raise HTTPException(status_code=400, detail="报告尚未生成完成，无法导出")
    
    # 如果已经有对应的文件，直接返回
    if report.file_path and report.file_format == request.format and os.path.exists(report.file_path):
        report.downloaded_count += 1
        report.last_downloaded_at = datetime.now()
        db.commit()
        
        base_title = report.report_title or '财务分析报告'
        invalid_chars = '<>:"/\\|?*'
        safe_title = ''.join(c for c in base_title if c not in invalid_chars).strip()
        if not safe_title:
            safe_title = '财务分析报告'
        filename = f"{safe_title}.{request.format}"
        
        return _file_response_with_chinese_filename(
            file_path=report.file_path,
            filename=filename,
            media_type=(
                "application/pdf" if request.format == "pdf" 
                else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )
        )
    
    # 否则生成导出文件（这里使用简单的占位实现）
    try:
        # 构建导出目录
        export_dir = os.path.join(settings.UPLOAD_DIR, "exports")
        os.makedirs(export_dir, exist_ok=True)
        
        # 生成文件名
        base_title = report.report_title or '财务分析报告'
        # 清理文件名中的非法字符，但保留中文
        invalid_chars = '<>:"/\\|?*'
        safe_title = ''.join(c for c in base_title if c not in invalid_chars).strip()
        if not safe_title:
            safe_title = '财务分析报告'
        # 添加报告编号（如果有）
        if report.report_no:
            filename = f"{safe_title}_{report.report_no}.{request.format}"
        else:
            filename = f"{safe_title}.{request.format}"
        file_path = os.path.join(export_dir, filename)
        
        # 这里是简化实现，实际项目中应该使用 python-docx 或 reportlab 等库生成真实的文档
        # 我们生成一个简单的文本文件作为占位
        if request.format == "docx":
            _generate_simple_docx(report, file_path, request, db)
        else:
            _generate_simple_pdf(report, file_path, request, db)
        
        # 更新报告记录
        report.file_path = file_path
        report.file_format = request.format
        report.file_size = os.path.getsize(file_path)
        report.downloaded_count += 1
        report.last_downloaded_at = datetime.now()
        db.commit()
        
        return _file_response_with_chinese_filename(
            file_path=file_path,
            filename=filename,
            media_type=(
                "application/pdf" if request.format == "pdf" 
                else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )
        )
        
    except Exception as e:
        logger.error(f"[Report Export] 导出报告失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")


def _generate_simple_docx(report: Report, file_path: str, request: ExportReportRequest, db: Session):
    """生成 Word 文档"""
    try:
        from docx import Document
        from docx.shared import Pt, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        
        doc = Document()
        
        # 设置默认字体
        style = doc.styles['Normal']
        style.font.name = '微软雅黑'
        style.font.size = Pt(11)
        
        # 标题
        title = doc.add_heading(report.report_title, level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # 报告编号
        if report.report_no:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(f"报告编号：{report.report_no}")
            run.font.size = Pt(10)
            run.font.color.rgb = None
        
        doc.add_paragraph()  # 空行
        
        # 报告摘要
        if report.report_summary:
            doc.add_heading('报告摘要', level=1)
            # 处理摘要文本，按段落分割
            summary_text = report.report_summary or ''
            for para in summary_text.split('\n'):
                if para.strip():
                    doc.add_paragraph(para.strip())
        
        # 报告内容（各章节）
        if report.report_content:
            try:
                rc = report.report_content
                if isinstance(rc, str):
                    rc = json.loads(rc)
                if isinstance(rc, dict):
                    chapters = rc.get('chapters', [])
                    for chapter in chapters:
                        if isinstance(chapter, dict):
                            chap_no = chapter.get('chapter_no', '')
                            chap_title = chapter.get('title', '') or chapter.get('chapter_title', '')
                            chap_content = chapter.get('content', '') or chapter.get('chapter_content', '')
                            
                            # 章节标题
                            if chap_title:
                                full_title = f"{chap_no} {chap_title}".strip() if chap_no else chap_title
                                doc.add_heading(full_title, level=1)
                            
                            # 章节内容（如果有直接的 content 字段）
                            if chap_content:
                                for para in str(chap_content).split('\n'):
                                    if para.strip():
                                        doc.add_paragraph(para.strip())
                            
                            # 章节内的小节（sections 结构）
                            sections = chapter.get('sections', [])
                            for sec in sections:
                                if isinstance(sec, dict):
                                    sec_no = sec.get('section_no', '')
                                    sec_title = sec.get('title', '') or sec.get('section_title', '')
                                    if sec_title:
                                        full_sec_title = f"{sec_no} {sec_title}".strip() if sec_no else sec_title
                                        doc.add_heading(full_sec_title, level=2)
                                    
                                    # 小节内的段落
                                    paragraphs = sec.get('paragraphs', [])
                                    for para in paragraphs:
                                        if isinstance(para, dict):
                                            para_content = para.get('content', '')
                                            if para_content:
                                                doc.add_paragraph(para_content)
                                        elif isinstance(para, str):
                                            if para.strip():
                                                doc.add_paragraph(para.strip())
                                    
                                    # 小节的直接 content 字段（兼容旧格式）
                                    sec_content = sec.get('content', '')
                                    if sec_content and not paragraphs:
                                        for para in str(sec_content).split('\n'):
                                            if para.strip():
                                                doc.add_paragraph(para.strip())
            except (json.JSONDecodeError, TypeError) as e:
                logger.warning(f"[Docx Export] 解析报告内容失败: {e}")
        
        # 引用列表
        if request.include_citations:
            citations = db.query(Citation).filter(
                Citation.report_id == report.id,
                Citation.is_deleted == False
            ).all()
            if citations:
                doc.add_heading('数据引用来源', level=1)
                for i, cit in enumerate(citations, 1):
                    p = doc.add_paragraph()
                    run = p.add_run(f"[{i}] ")
                    run.bold = True
                    if cit.context_text:
                        p.add_run(cit.context_text)
                    elif cit.source_name:
                        p.add_run(cit.source_name)
        
        # 冲突列表
        if request.include_conflicts:
            conflicts = db.query(ConflictItem).filter(
                ConflictItem.task_id == report.task_id,
                ConflictItem.is_deleted == False
            ).all()
            if conflicts:
                doc.add_heading('勾稽冲突检测', level=1)
                for i, conf in enumerate(conflicts, 1):
                    p = doc.add_paragraph()
                    run = p.add_run(f"{i}. {conf.conflict_type}")
                    run.bold = True
                    if conf.severity_level:
                        run.add_text(f"（{conf.severity_level}）")
                    if conf.subject_name:
                        p.add_run(f"\n涉及项目：{conf.subject_name}")
                    if conf.description:
                        p.add_run(f"\n{conf.description}")
        
        doc.save(file_path)
        logger.info(f"[Docx Export] Word文档生成成功: {file_path}")
        
    except ImportError:
        # 如果没有 python-docx，就生成一个简单的文本文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"{report.report_title}\n\n")
            if report.report_summary:
                f.write("报告摘要\n")
                f.write(report.report_summary + "\n\n")
            f.write("（这是一个导出占位文件，安装 python-docx 库后可生成真实的 Word 文档）\n")
    except Exception as e:
        logger.error(f"[Docx Export] 生成Word文档失败: {e}", exc_info=True)
        raise


def _generate_simple_pdf(report: Report, file_path: str, request: ExportReportRequest, db: Session):
    """生成 PDF 文档（使用 Platypus 自动排版，支持中文和自动换页）"""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        
        # 注册中文字体
        font_name = "Helvetica"
        font_bold_name = "Helvetica-Bold"
        try:
            font_paths = [
                (r"C:\Windows\Fonts\msyh.ttc", 0, "MSYH", "MSYH-Bold"),  # 微软雅黑
                (r"C:\Windows\Fonts\simhei.ttf", None, "SimHei", "SimHei"),  # 黑体
                (r"C:\Windows\Fonts\simsun.ttc", 0, "SimSun", "SimSun"),    # 宋体
            ]
            for fp_info in font_paths:
                fp = fp_info[0]
                if os.path.exists(fp):
                    try:
                        if fp_info[1] is not None:
                            # TTC 字体
                            from reportlab.pdfbase.ttfonts import TTFont
                            pdfmetrics.registerFont(TTFont("ChineseFont", fp, subfontIndex=fp_info[1]))
                        else:
                            pdfmetrics.registerFont(TTFont("ChineseFont", fp))
                        font_name = "ChineseFont"
                        font_bold_name = "ChineseFont"
                        break
                    except Exception:
                        continue
        except Exception:
            pass
        
        # 创建 PDF 文档
        doc = SimpleDocTemplate(
            file_path,
            pagesize=A4,
            leftMargin=2*cm,
            rightMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm,
        )
        
        # 定义样式
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontName=font_bold_name,
            fontSize=18,
            alignment=TA_CENTER,
            spaceAfter=20,
        )
        
        h1_style = ParagraphStyle(
            'CustomH1',
            parent=styles['Heading1'],
            fontName=font_bold_name,
            fontSize=15,
            spaceBefore=15,
            spaceAfter=10,
        )
        
        h2_style = ParagraphStyle(
            'CustomH2',
            parent=styles['Heading2'],
            fontName=font_bold_name,
            fontSize=13,
            spaceBefore=10,
            spaceAfter=8,
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontName=font_name,
            fontSize=11,
            leading=18,
            spaceAfter=8,
            firstLineIndent=22,  # 首行缩进
        )
        
        noindent_style = ParagraphStyle(
            'CustomNoIndent',
            parent=styles['Normal'],
            fontName=font_name,
            fontSize=11,
            leading=18,
            spaceAfter=8,
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontName=font_name,
            fontSize=10,
            alignment=TA_CENTER,
            textColor='#666666',
            spaceAfter=20,
        )
        
        # 构建内容
        story = []
        
        # 标题
        story.append(Paragraph(report.report_title, title_style))
        
        # 报告编号
        if report.report_no:
            story.append(Paragraph(f"报告编号：{report.report_no}", subtitle_style))
        
        story.append(Spacer(1, 10))
        
        # 报告摘要
        if report.report_summary:
            story.append(Paragraph("报告摘要", h1_style))
            summary_text = report.report_summary or ''
            for para in summary_text.split('\n'):
                if para.strip():
                    # 转义 HTML 特殊字符
                    safe_text = para.strip().replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    story.append(Paragraph(safe_text, normal_style))
        
        # 报告内容（各章节）
        if report.report_content:
            try:
                rc = report.report_content
                if isinstance(rc, str):
                    rc = json.loads(rc)
                if isinstance(rc, dict):
                    chapters = rc.get('chapters', [])
                    for chapter in chapters:
                        if isinstance(chapter, dict):
                            chap_no = chapter.get('chapter_no', '')
                            chap_title = chapter.get('title', '') or chapter.get('chapter_title', '')
                            chap_content = chapter.get('content', '') or chapter.get('chapter_content', '')
                            
                            # 章节标题
                            if chap_title:
                                full_title = f"{chap_no} {chap_title}".strip() if chap_no else chap_title
                                safe_title = full_title.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                                story.append(Paragraph(safe_title, h1_style))
                            
                            # 章节内容（如果有直接的 content 字段）
                            if chap_content:
                                for para in str(chap_content).split('\n'):
                                    if para.strip():
                                        safe_text = para.strip().replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                                        story.append(Paragraph(safe_text, normal_style))
                            
                            # 章节内的小节（sections 结构）
                            sections = chapter.get('sections', [])
                            for sec in sections:
                                if isinstance(sec, dict):
                                    sec_no = sec.get('section_no', '')
                                    sec_title = sec.get('title', '') or sec.get('section_title', '')
                                    if sec_title:
                                        full_sec_title = f"{sec_no} {sec_title}".strip() if sec_no else sec_title
                                        safe_title = full_sec_title.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                                        story.append(Paragraph(safe_title, h2_style))
                                    
                                    # 小节内的段落
                                    paragraphs = sec.get('paragraphs', [])
                                    for para in paragraphs:
                                        if isinstance(para, dict):
                                            para_content = para.get('content', '')
                                            if para_content:
                                                safe_text = para_content.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                                                story.append(Paragraph(safe_text, normal_style))
                                        elif isinstance(para, str):
                                            if para.strip():
                                                safe_text = para.strip().replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                                                story.append(Paragraph(safe_text, normal_style))
                                    
                                    # 小节的直接 content 字段（兼容旧格式）
                                    sec_content = sec.get('content', '')
                                    if sec_content and not paragraphs:
                                        for para in str(sec_content).split('\n'):
                                            if para.strip():
                                                safe_text = para.strip().replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                                                story.append(Paragraph(safe_text, normal_style))
            except (json.JSONDecodeError, TypeError) as e:
                logger.warning(f"[Pdf Export] 解析报告内容失败: {e}")
        
        # 引用列表
        if request.include_citations:
            citations = db.query(Citation).filter(
                Citation.report_id == report.id,
                Citation.is_deleted == False
            ).all()
            if citations:
                story.append(Paragraph("数据引用来源", h1_style))
                for i, cit in enumerate(citations, 1):
                    text = f"[{i}] "
                    if cit.context_text:
                        text += cit.context_text
                    elif cit.source_name:
                        text += cit.source_name
                    safe_text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    story.append(Paragraph(safe_text, noindent_style))
        
        # 冲突列表
        if request.include_conflicts:
            conflicts = db.query(ConflictItem).filter(
                ConflictItem.task_id == report.task_id,
                ConflictItem.is_deleted == False
            ).all()
            if conflicts:
                story.append(Paragraph("勾稽冲突检测", h1_style))
                for i, conf in enumerate(conflicts, 1):
                    text = f"<b>{i}. {conf.conflict_type}"
                    if conf.severity_level:
                        text += f"（{conf.severity_level}）"
                    text += "</b>"
                    if conf.subject_name:
                        text += f"<br/>涉及项目：{conf.subject_name}"
                    if conf.description:
                        text += f"<br/>{conf.description}"
                    safe_text = text.replace('&', '&amp;')
                    story.append(Paragraph(safe_text, noindent_style))
        
        # 生成 PDF
        doc.build(story)
        logger.info(f"[Pdf Export] PDF文档生成成功: {file_path}")
        
    except ImportError:
        # 如果没有 reportlab，就生成一个简单的文本文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"{report.report_title}\n\n")
            if report.report_summary:
                f.write("报告摘要\n")
                f.write(report.report_summary + "\n\n")
            f.write("（这是一个导出占位文件，安装 reportlab 库后可生成真实的 PDF 文档）\n")
    except Exception as e:
        logger.error(f"[Pdf Export] 生成PDF文档失败: {e}", exc_info=True)
        raise



@router.get("/{report_id}/download")
async def download_report(
    report_id: int,
    format: str = "docx",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """下载报告（兼容旧接口）"""
    
    if format not in ["pdf", "docx"]:
        format = "docx"
    
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.is_deleted == False
    ).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")
    
    # 验证权限
    task = db.query(UploadTask).filter(
        UploadTask.id == report.task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=403, detail="无权限下载该报告")
    
    # 如果已有对应格式的文件，直接返回
    if report.file_path and report.file_format == format and os.path.exists(report.file_path):
        report.downloaded_count += 1
        report.last_downloaded_at = datetime.now()
        db.commit()
        
        filename = f"{report.report_title}.{format}"
        return _file_response_with_chinese_filename(
            file_path=report.file_path,
            filename=filename,
            media_type=(
                "application/pdf" if format == "pdf" 
                else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )
        )
    
    # 否则调用导出接口生成
    export_request = ExportReportRequest(format=format)
    return await export_report(report_id, export_request, current_user, db)


@router.get("/compare/available-reports")
async def get_available_compare_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取可用于多期对比的报告列表"""
    reports = db.query(Report).join(
        UploadTask, Report.task_id == UploadTask.id
    ).filter(
        Report.is_deleted == False,
        Report.generation_status == "completed",
        UploadTask.user_id == current_user.id
    ).order_by(Report.created_at.desc()).all()
    
    items = []
    type_names = {"standard": "标准报告", "detailed": "详细报告", "brief": "简版报告"}
    
    for r in reports:
        task = r.task
        metric_count = db.query(MetricsResult).filter(MetricsResult.task_id == r.task_id).count()
        
        if metric_count == 0:
            continue
        
        items.append({
            "id": str(r.id),
            "name": r.report_title,
            "period": type_names.get(r.report_type, r.report_type),
            "year": task.report_period[:4] if task and task.report_period and len(task.report_period) >= 4 else 0,
            "company": task.company_name if task else "",
            "createTime": r.created_at.strftime("%Y-%m-%d") if r.created_at else "",
            "task_id": r.task_id,
            "report_period": task.report_period if task else "",
        })
    
    return success_response({
        "items": items,
        "total": len(items)
    })


@router.post("/compare")
async def compare_reports(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """多期报告对比分析"""
    report_ids = body.get("report_ids", [])
    
    if not report_ids or len(report_ids) < 2:
        raise HTTPException(status_code=400, detail="请至少选择2份报告进行对比")
    
    if len(report_ids) > 4:
        raise HTTPException(status_code=400, detail="最多只能选择4份报告进行对比")
    
    reports = db.query(Report).join(
        UploadTask, Report.task_id == UploadTask.id
    ).filter(
        Report.id.in_(report_ids),
        Report.is_deleted == False,
        Report.generation_status == "completed",
        UploadTask.user_id == current_user.id
    ).all()
    
    if len(reports) < 2:
        raise HTTPException(status_code=400, detail="有效的报告数量不足2份")
    
    task_ids = [r.task_id for r in reports]
    
    all_metrics = db.query(MetricsResult).filter(
        MetricsResult.task_id.in_(task_ids),
        MetricsResult.calculation_status == "success"
    ).all()
    
    metric_map = {}
    for m in all_metrics:
        if m.metric_code not in metric_map:
            metric_map[m.metric_code] = {
                "name": m.metric_name,
                "category": m.metric_category,
                "unit": m.metric_unit,
                "values": {},
                "changes": {}
            }
        report = next((r for r in reports if r.task_id == m.task_id), None)
        if report:
            period_key = str(report.id)
            metric_map[m.metric_code]["values"][period_key] = m.metric_value or 0
    
    report_info_list = []
    for r in reports:
        task = r.task
        report_info_list.append({
            "id": str(r.id),
            "name": r.report_title,
            "period": task.report_period if task else "",
            "year": task.report_period[:4] if task and task.report_period and len(task.report_period) >= 4 else 0,
            "company": task.company_name if task else "",
            "createTime": r.created_at.strftime("%Y-%m-%d") if r.created_at else "",
        })
    
    report_info_list.sort(key=lambda x: x["year"], reverse=True)
    
    sorted_report_ids = [r["id"] for r in report_info_list]
    
    metrics_result = []
    for code, data in metric_map.items():
        changes = {}
        for i in range(len(sorted_report_ids) - 1):
            current_id = sorted_report_ids[i]
            prev_id = sorted_report_ids[i + 1]
            current_val = data["values"].get(current_id, 0)
            prev_val = data["values"].get(prev_id, 0)
            
            if prev_val != 0:
                change_value = current_val - prev_val
                change_percentage = (change_value / abs(prev_val)) * 100
                if change_value > 0:
                    trend = "up"
                elif change_value < 0:
                    trend = "down"
                else:
                    trend = "flat"
            else:
                change_value = current_val
                change_percentage = 100 if current_val > 0 else 0
                trend = "up" if current_val > 0 else "flat"
            
            changes[current_id] = {
                "value": round(change_value, 2),
                "percentage": round(change_percentage, 2),
                "trend": trend
            }
        
        metrics_result.append({
            "code": code,
            "name": data["name"],
            "category": data["category"],
            "unit": data["unit"],
            "values": data["values"],
            "changes": changes,
        })
    
    metrics_result.sort(key=lambda x: (x["category"], x["name"]))
    
    categories = list(set([m["category"] for m in metrics_result]))
    categories.sort()
    
    return success_response({
        "reports": report_info_list,
        "metrics": metrics_result,
        "categories": categories,
        "total_metrics": len(metrics_result)
    })


