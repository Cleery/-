
# 进入后端目录
cd ruoyi-fastapi-backend


#激活虚拟环境
conda activate ruoyi-fastapi
# 运行后端
python app.py --env=dev
```
或者双击start.bat 直接启动

#### 访问

```bash
# 默认账号密码
账号：admin
密码：admin123

```



```bash
# 配置环境
在.env.prod文件中配置生产环境的数据库和redis或后续其他服务

# 运行后端
python3 app.py --env=prod
```


