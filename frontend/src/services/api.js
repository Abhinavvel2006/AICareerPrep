import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
})

export const careerPrepApi = {
  uploadResume(file) {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/resume/upload', formData)
  },

  analyzeResume(file) {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/resume/analyze', formData)
  },

  analyzeJob(file) {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/job/analyze', formData)
  },

  analyzeJobText(text) {
    const formData = new FormData()
    formData.append('text', text)
    return api.post('/job/analyze', formData)
  },

  
  analyzeMatching(resumeId, jobRequirementId, resumeAnalysis, jobAnalysis) {
    return api.post('/matching/analyze', {
      resume_id: Number(resumeId),
      job_requirement_id: Number(jobRequirementId),
      resume_analysis: resumeAnalysis,
      job_analysis: jobAnalysis,
    })
  },

}
