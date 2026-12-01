window.STUDY_DATA = {
  subjects: [
    {id:"triet", name:"Triết học Mác-Lênin", code:"TRIẾT", icon:"T", chapters:["Chương 1","Chương 2","Chương 3","Chương 4"], count:120},
    {id:"vat-ly", name:"Vật lý", code:"LÝ", icon:"V", chapters:["Chương 1","Chương 2","Chương 3","Chương 4","Chương 5"], count:180},
    {id:"tieng-trung", name:"Tiếng Trung", code:"中文", icon:"中", chapters:["Bài 1","Bài 2","Bài 3","Bài 4"], count:95}
  ],
  questions: [
    {id:"t1",subject:"triet",chapter:"Chương 1",type:"Lý thuyết",level:1,q:"Triết học nghiên cứu những vấn đề chung nhất của thế giới và vị trí của con người trong thế giới đó.",opts:["Đúng","Sai","Không xác định","Cả A và B"],answer:"A",verified:true,confidence:.98},
    {id:"t2",subject:"triet",chapter:"Chương 1",type:"Khái niệm",level:2,q:"Vấn đề cơ bản của triết học là quan hệ giữa vật chất và ý thức.",opts:["Đúng","Sai","Chỉ nghiên cứu vật chất","Chỉ nghiên cứu ý thức"],answer:"A",verified:true,confidence:.96},
    {id:"v1",subject:"vat-ly",chapter:"Chương 1",type:"Tính toán",level:2,q:"Một vật chuyển động đều với vận tốc 10 m/s trong 5 s. Quãng đường vật đi được là bao nhiêu?",opts:["2 m","15 m","50 m","100 m"],answer:"C",verified:true,confidence:.99},
    {id:"v2",subject:"vat-ly",chapter:"Chương 1",type:"Lý thuyết",level:1,q:"Đơn vị SI của lực là gì?",opts:["Joule","Newton","Watt","Pascal"],answer:"B",verified:true,confidence:.99},
    {id:"v3",subject:"vat-ly",chapter:"Chương 2",type:"Tính toán",level:3,q:"Một vật có khối lượng 2 kg chuyển động với vận tốc 3 m/s. Động lượng của vật có độ lớn bằng:",opts:["1 kg·m/s","5 kg·m/s","6 kg·m/s","9 kg·m/s"],answer:"C",verified:true,confidence:.99},
    {id:"c1",subject:"tieng-trung",chapter:"Bài 1",type:"Từ vựng",level:1,q:"“你好” thường được dùng với nghĩa nào?",opts:["Cảm ơn","Xin chào","Tạm biệt","Xin lỗi"],answer:"B",verified:true,confidence:.99}
  ]
};