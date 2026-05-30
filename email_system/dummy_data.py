"""더미 이메일 데이터 + 로컬 데이터 초기 시드.

raw 메일(payload/headers) 형태로 두고,
tools.format_email() 이 처리하기 편한 Email 객체로 변환한다.
"""
from __future__ import annotations

# 내 이메일 주소 (수신자 = 나)
MY_EMAIL = "me@myteam.com"

# raw 형태의 더미 메일 목록 (payload/headers 구조).
RAW_EMAILS = [
    {
        "id": "msg-1001",
        "threadId": "thread-1001",
        "internalDate": "1748563200000",  # 2025-05-30 09:00 (epoch ms)
        "payload": {
            "headers": [
                {"name": "From", "value": "Lottery Center <winner@free-money.biz>"},
                {"name": "To", "value": MY_EMAIL},
                {"name": "Subject", "value": "축하합니다! 당신이 100만 달러에 당첨되었습니다!!!"},
            ],
            "body": "지금 바로 링크를 클릭하고 계좌 정보를 입력하세요. 무료 상금을 받으세요! viagra 무료 대출 클릭",
        },
    },
    {
        "id": "msg-1002",
        "threadId": "thread-1002",
        "internalDate": "1748566800000",  # 10:00
        "payload": {
            "headers": [
                {"name": "From", "value": "Cheap Pharma <sales@pillsdiscount.ru>"},
                {"name": "To", "value": MY_EMAIL},
                {"name": "Subject", "value": "70% 할인 viagra 특가 세일"},
            ],
            "body": "오늘만 특가! 클릭하여 무료 샘플을 받으세요.",
        },
    },
    {
        "id": "msg-1003",
        "threadId": "thread-1003",
        "internalDate": "1748570400000",  # 11:00
        "payload": {
            "headers": [
                {"name": "From", "value": "GitHub <notifications@github.com>"},
                {"name": "To", "value": MY_EMAIL},
                {"name": "Subject", "value": "[no-reply] 빌드가 성공적으로 완료되었습니다"},
            ],
            "body": "CI 파이프라인이 통과했습니다. 이 메일은 발신 전용입니다. 회신하지 마세요.",
        },
    },
    {
        "id": "msg-1004",
        "threadId": "thread-1004",
        "internalDate": "1748574000000",  # 12:00
        "payload": {
            "headers": [
                {"name": "From", "value": "박지훈 팀장 <jihoon.park@myteam.com>"},
                {"name": "To", "value": MY_EMAIL},
                {"name": "Subject", "value": "Q1 마케팅 예산 승인 요청 — 결정 필요"},
            ],
            "body": "A안(보수적, 5천만원)과 B안(공격적, 1억원) 중 어느 쪽으로 진행할지 "
                    "내일까지 결정해 주셔야 합니다. 승인 부탁드립니다.",
        },
    },
    {
        "id": "msg-1005",
        "threadId": "thread-1005",
        "internalDate": "1748577600000",  # 13:00
        "payload": {
            "headers": [
                {"name": "From", "value": "이서연 <seoyeon.lee@client.com>"},
                {"name": "To", "value": MY_EMAIL},
                {"name": "Subject", "value": "내일 오후 2시~3시 미팅 가능하신가요?"},
            ],
            "body": "프로젝트 킥오프 관련해서 내일 14:00~15:00 에 미팅 가능하실까요? "
                    "가능 여부 회신 부탁드립니다.",
        },
    },
    {
        "id": "msg-1006",
        "threadId": "thread-1006",
        "internalDate": "1748581200000",  # 14:00
        "payload": {
            "headers": [
                {"name": "From", "value": "김민수 <minsu.kim@client.com>"},
                {"name": "To", "value": MY_EMAIL},
                {"name": "Subject", "value": "내일 오전 10시~11시 통화 가능할까요?"},
            ],
            "body": "계약 건으로 내일 10:00~11:00 에 잠깐 통화 가능하실까요? 회신 주세요.",
        },
    },
    {
        "id": "msg-1007",
        "threadId": "thread-1007",
        "internalDate": "1748584800000",  # 15:00
        "payload": {
            "headers": [
                {"name": "From", "value": "HR팀 <hr@myteam.com>"},
                {"name": "To", "value": [MY_EMAIL, "all-staff@myteam.com"]},
                {"name": "Subject", "value": "[공지] 사내 체육대회 안내 (참고용)"},
            ],
            "body": "다음 달 사내 체육대회가 예정되어 있습니다. 자세한 내용은 추후 공지합니다. "
                    "별도 회신은 필요 없습니다.",
        },
    },
    {
        "id": "msg-1008",
        "threadId": "thread-1008",
        "internalDate": "1748588400000",  # 16:00
        "payload": {
            "headers": [
                {"name": "From", "value": "Prince Scammer <prince@free-money.biz>"},
                {"name": "To", "value": MY_EMAIL},
                {"name": "Subject", "value": "긴급: 유산 상속 안내"},
            ],
            "body": "당신에게 거액의 유산이 있습니다. 수수료만 송금하면 무료로 받을 수 있습니다.",
        },
    },
    {
        "id": "msg-1009",
        "threadId": "thread-1009",
        "internalDate": "1748592000000",  # 17:00
        "payload": {
            "headers": [
                {"name": "From", "value": "정관리 <admin@myteam.com>"},
                {"name": "To", "value": MY_EMAIL},
                {"name": "Subject", "value": "주간 서버 점검 완료 보고"},
            ],
            "body": "이번 주 서버 점검이 정상적으로 완료되었습니다. 별도 조치는 필요 없습니다. 참고 바랍니다.",
        },
    },
    {
        "id": "msg-1010",
        "threadId": "thread-1010",
        "internalDate": "1748595600000",  # 18:00
        "payload": {
            "headers": [
                {"name": "From", "value": "최영업 <sales@partner.com>"},
                {"name": "To", "value": MY_EMAIL},
                {"name": "Subject", "value": "제품 소개 자료 요청드립니다"},
            ],
            "body": "안녕하세요, 귀사의 제품 소개 자료(브로셔)를 받아볼 수 있을까요? 회신 부탁드립니다.",
        },
    },
]


# 로컬 스팸 DB 초기값 (이미 등록된 스팸 sender)
SEED_SPAM_DB = {
    "spammers": [
        {"email": "winner@free-money.biz", "name": "Lottery Center", "added_at": "2025-05-01T00:00:00"},
    ]
}

# 내 스케줄 (몇 시~몇 시 차 있음). 날짜는 더미 기준 '내일' = 2025-05-31.
SEED_SCHEDULE = {
    "events": [
        {"title": "기존 팀 스탠드업", "date": "2025-05-31", "start": "10:00", "end": "11:00"},
    ]
}
