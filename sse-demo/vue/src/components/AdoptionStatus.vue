<template>
  <div class="adoption-status">
    <h2 class="page-title">报表</h2>
    <div class="action-bar">
      <el-button type="primary">导出报表</el-button>
      <div class="search-box">
        <el-input placeholder="搜记录" style="width: 200px; margin-right: 10px;"></el-input>
        <el-button type="primary">搜索</el-button>
      </div>
    </div>
    <div class="stats-card">
      <el-row :gutter="20">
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
              <div class="stat-label">已通过申请</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">5</div>
              <div class="stat-label">已拒绝申请</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="stat-item">
              <div class="stat-value">25</div>
              <div class="stat-label">总申请数</div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>
    <div class="table-container">
      <el-table :data="adoptionRecords" style="width: 100%">
        <el-table-column type="selection" width="55"></el-table-column>
        <el-table-column prop="id" label="申请编号" width="120"></el-table-column>
        <el-table-column prop="petName" label="宠物名称" width="120"></el-table-column>
        <el-table-column prop="applicant" label="申请人" width="120"></el-table-column>
        <el-table-column prop="applicationTime" label="申请时间"></el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template slot-scope="scope">
            <el-tag :type="getStatusType(scope.row.status)">{{ scope.row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template slot-scope="scope">
            <el-button type="primary" size="small" style="margin-right: 10px;">查看</el-button>
            <el-button type="success" size="small" v-if="scope.row.status === '待处理'">通过</el-button>
            <el-button type="danger" size="small" v-if="scope.row.status === '待处理'">拒绝</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
    <div class="pagination">
      <el-pagination
        layout="prev, pager, next"
        :total="10"
        :current-page="1"
        :page-size="10"
        @current-change="handleCurrentChange"
      ></el-pagination>
    </div>
  </div>
</template>

<script>
export default {
  name: 'AdoptionStatus',
  data() {
    return {
      adoptionRecords: [
        {
          id: 'AP001',
          petName: '小白',
          applicant: '张三',
          applicationTime: '2024-01-05 17:02:32',
          status: '待处理'
        },
        {
          id: 'AP002',
          petName: '小黑',
          applicant: '李四',
          applicationTime: '2024-01-05 17:02:32',
          status: '已通过'
        },
        {
          id: 'AP003',
          petName: '小花',
          applicant: '王五',
          applicationTime: '2024-01-10 04:25:22',
          status: '已拒绝'
        },
        {
          id: 'AP004',
          petName: '小黄',
          applicant: '赵六',
          applicationTime: '2024-01-10 21:16:43',
          status: '待处理'
        },
        {
          id: 'AP005',
          petName: '小棕',
          applicant: '钱七',
          applicationTime: '2024-01-11 09:30:00',
          status: '已通过'
        }
      ]
    }
  },
  methods: {
    handleCurrentChange(val) {
      console.log(`当前页: ${val}`);
    },
    getStatusType(status) {
      switch (status) {
        case '待处理':
          return 'warning';
        case '已通过':
          return 'success';
        case '已拒绝':
          return 'danger';
        default:
          return '';
      }
    }
  }
}
</script>

<style scoped>
.adoption-status {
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

.action-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 15px;
  background-color: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.search-box {
  display: flex;
  align-items: center;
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

.table-container {
  background-color: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  overflow: hidden;
  margin-bottom: 20px;
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  margin-top: 20px;
}
</style>