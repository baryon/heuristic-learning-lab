// Run in the loaded local T44 research replay.
(async()=>{
 function check(cond,msg){if(!cond)throw Error(msg)}
 let total=0,alts=0
 for(const m of ["X","B","E1","E2","N","K"])for(const a of ["T","W","I","V"]){
   $("mode").value=m;$("arm").value=a;setup()
   check(group.length===400&&mode===m,"sample")
   for(let i=0;i<4;i++){
     if($("filter").options[i].disabled)continue
     $("filter").value=i;pick();move(1)
     const d=current()
     check(i===0||category(d)===i,'filter')
     for(const fld of [0,1])for(let n=0;n<=28;n++){
       $("display").value=fld;seek(n)
       for(const [j,p] of [a,"S"].entries()){
         const el=document.querySelectorAll("article")[j],r=d.runs[m]["run"+p][n]
         check(el.querySelectorAll(".next").length===+!!n,'probe')
         const cells=[...el.querySelectorAll(".cell")]
         check(cells.map(c=>c.textContent).join("")===r[fld],'table')
         check(cells.every((c,k)=>c.classList.contains("wrong")===(truth(d,n)[k]!==r[fld][k])),'mistakes')
         const values=[...el.querySelectorAll("strong")].map(c=>parseInt(c.textContent))
         check(values[0]===r[7]&&values[1]===49-count(d,n,p)&&values[2]===r[6],'score')
         check(el.querySelectorAll(".track button").length===28,'steps')
         total++
       }
     }
   }
 }
 $("display").value=0
 for(const m of ["X","K","B","N","E1","E2"]){
   $("mode").value=m;$("arm").value="T";setup()
   for(const d of group){
     $("case").value=d.id;selectCase()
     const r=d.runs[m]
     check(selected.wait===r.S&&right==="S","default")
     for(const [i,o] of r.options.entries()){
       $("timings").children[i].click()
       const seq=r["run"+right]
       check(seq.length===29&&selected===o&&o.score===r.base+seq[28][7],"path")
       check((seq[d.start+15][0]===truth(d,d.start+15))===o.correct16,"exact")
       if(o.t!==null){
         check(t===o.t+1&&seq[t][4]===o.k,"redirect")
         alts++
       }
     }
   }
 }
 check(alts===4395,"all dates")
 example(1);check(t===25&&category(current())===2,"ready")
 example(2);check(selected.t===null,"never")
 example(3);check(t===19,"partial")
 example(4);check(mode==="B"&&category(current())===1,"sensor")
 example(0);check(category(current())===1&&t===18,"gain")
 $("less").click();check(t===17,"back");$("more").click();check(t===18,"advance")
 return [total,alts,document.body.scrollWidth,innerWidth]
})()
