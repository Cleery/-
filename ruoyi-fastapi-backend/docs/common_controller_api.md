# 通用模块 API 接口文档

## 概述
通用模块提供文件上传、下载、备份和恢复等功能，包含 9 个主要接口。

**Base URL**: `/common`  
**认证**: 需要登录认证 (PreAuthDependency)  
**标签**: 通用模块

---



## 2. 文件下载接口

### GET `/common/download`

**接口描述**: 用于下载下载目录中的文件

**请求参数**:
- **fileName** (string, required): 下载的文件名称
- **delete** (boolean, required): 是否在下载完成后删除文件

**响应**: 流式返回文件内容 (application/octet-stream)

**使用示例**:
```bash
curl -X GET "http://localhost:8000/common/download?fileName=example.pdf&delete=false" \
  -H "Authorization: Bearer your_token" \
  -O
```

---

## 3. 资源文件下载接口

### GET `/common/download/resource`

**接口描述**: 用于下载上传目录中的资源文件

**请求参数**:
- **resource** (string, required): 资源文件路径

**响应**: 流式返回文件内容 (application/octet-stream)

**使用示例**:
```bash
curl -X GET "http://localhost:8000/common/download/resource?resource=/profile/upload/2024/02/02/example.jpg" \
  -H "Authorization: Bearer your_token" \
  -O
```

---

## 4. 文件路径列表接口

### GET `/common/listFilePaths`

**接口描述**: 用于获取指定目录下的文件和子目录列表

**请求参数**:
- **directory** (string, optional): 目录路径，可选，默认为上传根目录

**响应格式**:
```json
{
  "code": 200,
  "msg": "操作成功",
  "data": [
    {
      "name": "example.jpg",
      "path": "upload/2024/02/02/example.jpg",
      "size": 102400,
      "isDir": false,
      "modifiedTime": "2024-02-02T14:30:22"
    },
    {
      "name": "documents",
      "path": "upload/documents",
      "size": 0,
      "isDir": true,
      "modifiedTime": "2024-02-02T10:15:30"
    }
  ]
}
```

**使用示例**:
```bash
curl -X GET "http://localhost:8000/common/listFilePaths?directory=upload/2024/02" \
  -H "Authorization: Bearer your_token"
```

---

## 5. 创建备份接口

### POST `/common/backup/create`

**接口描述**: 用于创建文件备份，支持选择性备份指定文件或目录

**请求体**:
```json
{
  "filePaths": [
    "upload/2024/02/02/example.jpg",
    "upload/documents/"
  ],
  "backupName": "重要文件备份",
  "description": "备份重要的上传文件和文档目录"
}
```

**响应格式**:
```json
{
  "code": 200,
  "msg": "操作成功",
  "data": {
    "backupId": "backup_20240202_143022",
    "backupPath": "/path/to/backup_20240202_143022",
    "fileCount": 15,
    "totalSize": 2048576
  }
}
```

**使用示例**:
```bash
curl -X POST "http://localhost:8000/common/backup/create" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_token" \
  -d '{
    "filePaths": ["upload/2024/02/02/example.jpg"],
    "backupName": "测试备份",
    "description": "测试文件备份功能"
  }'
```

---

## 6. 获取备份列表接口

### GET `/common/backup/list`

**接口描述**: 用于获取所有备份版本的列表

**响应格式**:
```json
{
  "code": 200,
  "msg": "操作成功",
  "data": [
    {
      "backupId": "backup_20240202_143022",
      "backupName": "重要文件备份",
      "description": "备份重要的上传文件",
      "createTime": "2024-02-02T14:30:22",
      "fileCount": 15,
      "totalSize": 2048576,
      "backupPath": "/path/to/backup_20240202_143022"
    },
    {
      "backupId": "backup_20240202_100000",
      "backupName": "定期备份",
      "description": "系统定期备份",
      "createTime": "2024-02-02T10:00:00",
      "fileCount": 8,
      "totalSize": 1024000,
      "backupPath": "/path/to/backup_20240202_100000"
    }
  ]
}
```

**使用示例**:
```bash
curl -X GET "http://localhost:8000/common/backup/list" \
  -H "Authorization: Bearer your_token"
```

---

## 7. 获取备份详情接口

### GET `/common/backup/detail`

**接口描述**: 用于获取指定备份的详细信息

**请求参数**:
- **backupId** (string, required): 备份ID

**响应格式**:
```json
{
  "code": 200,
  "msg": "操作成功",
  "data": {
    "backup_id": "backup_20240202_143022",
    "backup_name": "重要文件备份",
    "description": "备份重要的上传文件",
    "create_time": "2024-02-02T14:30:22.000000",
    "file_count": 2,
    "total_size": 204800,
    "files": [
      {
        "original_path": "upload/2024/02/02/example.jpg",
        "backup_path": "upload/2024/02/02/example.jpg",
        "file_size": 102400,
        "file_name": "example.jpg"
      },
      {
        "original_path": "upload/2024/02/02/document.pdf",
        "backup_path": "upload/2024/02/02/document.pdf",
        "file_size": 102400,
        "file_name": "document.pdf"
      }
    ]
  }
}
```

**使用示例**:
```bash
curl -X GET "http://localhost:8000/common/backup/detail?backupId=backup_20240202_143022" \
  -H "Authorization: Bearer your_token"
```

---

## 8. 恢复文件接口

### POST `/common/backup/restore`

**接口描述**: 用于从指定备份版本恢复文件到目标位置

**请求体**:
```json
{
  "backupId": "backup_20240202_143022",
  "targetDirectory": "restore/2024-02-02",
  "selectedFiles": [
    "upload/2024/02/02/example.jpg",
    "upload/2024/02/02/document.pdf"
  ]
}
```

**请求参数说明**:
- **backupId** (string, required): 备份ID
- **targetDirectory** (string, optional): 目标目录，不提供则恢复到原位置
- **selectedFiles** (array, optional): 选择恢复的文件路径列表，不提供则恢复所有文件

**响应格式**:
```json
{
  "code": 200,
  "msg": "操作成功",
  "data": {
    "restoredFiles": [
      "upload/2024/02/02/example.jpg",
      "upload/2024/02/02/document.pdf"
    ],
    "targetDirectory": "restore/2024-02-02",
    "fileCount": 2
  }
}
```

**使用示例**:
```bash
# 恢复到新位置
curl -X POST "http://localhost:8000/common/backup/restore" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_token" \
  -d '{
    "backupId": "backup_20240202_143022",
    "targetDirectory": "restore/2024-02-02"
  }'

# 恢复到原位置
curl -X POST "http://localhost:8000/common/backup/restore" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_token" \
  -d '{
    "backupId": "backup_20240202_143022"
  }'
```

---

## 9. 删除备份接口

### DELETE `/common/backup/delete`

**接口描述**: 用于删除指定的备份版本

**请求参数**:
- **backupId** (string, required): 备份ID

**响应格式**:
```json
{
  "code": 200,
  "msg": "操作成功",
  "data": null
}
```

**使用示例**:
```bash
curl -X DELETE "http://localhost:8000/common/backup/delete?backupId=backup_20240202_143022" \
  -H "Authorization: Bearer your_token"
```

---

## 错误响应格式

当请求出现错误时，所有接口都会返回统一的错误格式：

```json
{
  "code": 500,
  "msg": "错误信息描述",
  "data": null
}
```

常见错误码：
- **400**: 请求参数错误
- **401**: 未授权访问
- **404**: 资源不存在
- **500**: 服务器内部错误

---

## 注意事项

1. **文件路径安全**: 所有文件路径都会进行安全检查，防止路径遍历攻击
2. **文件类型限制**: 上传文件需要符合系统配置的允许扩展名列表
3. **备份存储**: 备份文件存储在 `vf_admin/backup_path` 目录下
4. **权限控制**: 所有接口都需要通过认证才能访问
5. **文件大小**: 上传文件采用流式处理，支持大文件上传（默认10MB块大小）

---

## 目录结构

```
vf_admin/
├── upload_path/          # 上传文件存储目录
│   └── upload/
│       └── 2024/02/02/
├── download_path/        # 下载文件目录
└── backup_path/          # 备份存储目录
    ├── backup_20240202_143022/
    │   ├── files/        # 备份的实际文件
    │   └── manifest.json # 备份清单
    └── backup_20240202_150030/
        ├── files/
        └── manifest.json
```