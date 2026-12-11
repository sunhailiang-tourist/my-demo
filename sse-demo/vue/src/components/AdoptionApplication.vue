<template>
  <div class="adoption-application">
      <div style="position: absolute; top: 10px; right: 10px;z-index: 1000;">
    <BiddingPanel />
  </div>

    <h2 class="page-title">申请管理</h2>
    <div class="action-bar">
      <el-button type="primary">批量处理</el-button>
      <div class="search-box">
        <el-input placeholder="搜索申请" style="width: 200px; margin-right: 10px;"></el-input>
        <el-button type="primary">搜索</el-button>
      </div>
    </div>
    <div class="table-container">
      <el-table :data="applications" style="width: 100%">
        <el-table-column type="selection" width="55"></el-table-column>
        <el-table-column prop="id" label="申请编号" width="120"></el-table-column>
        <el-table-column prop="petName" label="宠物名称" width="120"></el-table-column>
        <el-table-column prop="applicant" label="申请人" width="120"></el-table-column>
        <el-table-column prop="phone" label="联系电话" width="150"></el-table-column>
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
        :total="12"
        :current-page="1"
        :page-size="10"
        @current-change="handleCurrentChange"
      ></el-pagination>
    </div>
  </div>
</template>

<script>
import BiddingPanel from './BiddingPanel.vue';

export default {
  name: 'AdoptionApplication',
  components: { BiddingPanel },

  data() {
    return {
      applications: [
        {
          id: 'AP001',
          petName: '小白',
          applicant: '张三',
          phone: '13800138000',
          applicationTime: '2024-01-05 17:02:32',
          status: '待处理'
        },
        {
          id: 'AP002',
          petName: '小黑',
          applicant: '李四',
          phone: '13900139000',
          applicationTime: '2024-01-05 17:02:32',
          status: '已通过'
        },
        {
          id: 'AP003',
          petName: '小花',
          applicant: '王五',
          phone: '13700137000',
          applicationTime: '2024-01-10 04:25:22',
          status: '已拒绝'
        },
        {
          id: 'AP004',
          petName: '小黄',
          applicant: '赵六',
          phone: '13600136000',
          applicationTime: '2024-01-10 21:16:43',
          status: '待处理'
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
.adoption-application {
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