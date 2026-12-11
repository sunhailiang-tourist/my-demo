<template>
  <div class="home">
    <h2 class="page-title">后台管理系统首页</h2>
    <div class="stats-card">
      <el-row :gutter="20">
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">25</div>
              <div class="stat-label">用户总数</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">15</div>
              <div class="stat-label">宠物总数</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">12</div>
              <div class="stat-label">待处理申请</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">8</div>
              <div class="stat-label">宠物</div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>
    <div class="recent-activities">
      <el-card shadow="hover">
        <template slot="header">
          <div class="card-header">
            <span>最近活动</span>
          </div>
        </template>
        <el-table :data="recentActivities" style="width: 100%">
          <el-table-column prop="time" label="时间" width="180"></el-table-column>
          <el-table-column prop="type" label="类型" width="120">
            <template slot-scope="scope">
              <el-tag :type="getActivityType(scope.row.type)">{{ scope.row.type }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="description" label="描述"></el-table-column>
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script>
export default {
  name: 'Home',
  data() {
    return {
      recentActivities: [
        {
          time: '2024-01-15 10:30:00',
          type: '用户注册',
          description: '新用户张三注册成功'
        },
        {
          time: '2024-01-15 09:15:00',
          type: '领养申请',
          description: '李四申请领养宠物小白'
        },
        {
          time: '2024-01-14 16:45:00',
          type: '申请通过',
          description: '王五的领养申请已通过'
        },
        {
          time: '2024-01-14 14:20:00',
          type: '宠物添加',
          description: '管理员添加了新宠物小花'
        },
        {
          time: '2024-01-14 10:00:00',
          type: '用户登录',
          description: '管理员登录系统'
        }
      ]
    }
  },
  methods: {
    getActivityType(type) {
      switch (type) {
        case '用户注册':
          return 'success';
        case '领养申请':
          return 'warning';
        case '申请通过':
          return 'success';
        case '宠物添加':
          return 'primary';
        case '用户登录':
          return 'info';
        default:
          return '';
      }
    }
  }
}
</script>

<style scoped>
.home {
  flex: 1;
  padding: 20px;
  margin-left: 200px;
  min-height: 100vh;
  background-color: #f5f5f5;
}

.page-title {
  font-size: 24px;
  font-weight: bold;
  margin-bottom: 20px;
  text-align: center;
  color: #333;
}

.stats-card {
  margin-bottom: 20px;
}

.stat-item {
  text-align: center;
  padding: 20px 0;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #2196f3;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  color: #666;
}

.recent-activities {
  margin-top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>