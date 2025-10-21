# PROMPTS DIRECTORY STRUCTURE

Thư mục này chứa tất cả các prompts và templates cho hệ thống chatbot quản lý chỗ ngồi FPT Software.

## CẤU TRÚC THƯ MỤC

```txt
prompts/
├── README.md                           # Tài liệu hướng dẫn
├── root_context/                       # Ngữ cảnh chính của chatbot
│   └── chatbot_description.txt         # Mô tả chi tiết chatbot
├── workflows/                          # Các quy trình chính
│   ├── booking_workflow.txt            # Quy trình đặt chỗ ngồi
│   ├── search_available_seats_workflow.txt  # Quy trình tìm kiếm chỗ trống
│   └── return_seats_workflow.txt       # Quy trình trả chỗ ngồi
├── validation/                         # Tiêu chí đánh giá
│   └── response_criteria.txt           # Tiêu chí đánh giá phản hồi
└── templates/                          # Templates để tạo prompt mới
    ├── chatbot_description_template.txt
    ├── response_criteria_template.txt
    └── workflow_template.txt
```

## MÔ TẢ CÁC THƯ MỤC

### root_context/

Chứa thông tin mô tả tổng quan về chatbot, bao gồm:

- Chức năng chính
- Phong cách tương tác
- Giới hạn hoạt động
- Thông tin liên hệ

### workflows/

Chứa các quy trình chính của chatbot:

#### booking_workflow.txt

- Quy trình đặt chỗ ngồi cho nhân viên
- Yêu cầu: account, seatcode, start date, end date
- Phân quyền: PM hoặc admin

#### search_available_seats_workflow.txt

- Quy trình tìm kiếm chỗ ngồi còn trống
- Yêu cầu: địa điểm văn phòng
- Phân quyền: Tất cả nhân viên FPT

#### return_seats_workflow.txt

- Quy trình trả chỗ ngồi hoặc lập lịch trả chỗ
- Yêu cầu: account, seatcode, end date
- Phân quyền: PM hoặc admin

### validation/

Chứa tiêu chí đánh giá chất lượng phản hồi của chatbot.

### templates/

Chứa các template để tạo prompts mới khi cần mở rộng chức năng.

## NGÔN NGỮ

- Tất cả prompts được viết bằng **Tiếng Việt**
- Chatbot giao tiếp hoàn toàn bằng Tiếng Việt
- Test cases và ví dụ đều sử dụng Tiếng Việt
