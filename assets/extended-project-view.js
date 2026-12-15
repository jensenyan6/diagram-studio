/* Layouts for project planning, incident review, and technical research. */
window.renderExtendedProject = function ({spec, mono, ink, outline, rule, palette, make, width, rect, block, line, text}) {
  const visual=spec.visual||{};
  const paths = [];
  const navy = mono ? ink : visual.emphasis??"#143B5B";
  const wire = mono ? ink : spec.type==="dependency-network"?"#285580":"#5D7E98";
  const muted = mono ? ink : "#4B6479";
  const white = "#FFFFFF";
  const red = mono ? [ink,white,outline] : ["#A1423B","#FAEEEA","#D8B3AD"];
  const groupTone = index => {
    const tone=palette[index%palette.length];
    if (mono || spec.type!=="story-map" || !visual.branchColors) return tone;
    return [visual.branchColors[index%visual.branchColors.length],tone[1],tone[2]];
  };
  const segmenter = typeof Intl.Segmenter === "function"
    ? new Intl.Segmenter("zh", {granularity:"word"}) : null;

  function wrap(value, available, size = 17, weight = 400) {
    if (!value) return [];
    const parts = value.split("\n");
    return parts.flatMap(part => {
      const words = segmenter ? Array.from(segmenter.segment(part), item => item.segment) : [...part];
      const units = words.flatMap(word => width(word,size,weight)>available ? [...word] : [word]);
      const lines = [];
      let current = "";
      for (const unit of units) {
        if (current.trim() && width(current+unit,size,weight)>available && unit.trim()) {
          lines.push(current.trimEnd());
          current = unit.trimStart();
        } else {
          current += unit;
        }
      }
      return [...lines,current.trimEnd()];
    });
  }

  function path(d, color = wire, stroke = visual.lineWidth??2) {
    paths.push(make("path",{d,fill:"none",stroke:color,"stroke-width":stroke,"stroke-linecap":"round","stroke-linejoin":"round"}));
  }

  function route(points, arrow = false, color = wire) {
    const [start, ...rest] = points;
    path("M "+start.join(" ")+" "+rest.map(point => "L "+point.join(" ")).join(" "),color);
    if (!arrow) return;
    const [a,b] = points.slice(-2);
    const length = Math.hypot(b[0]-a[0],b[1]-a[1]);
    const ux=(b[0]-a[0])/length, uy=(b[1]-a[1])/length;
    const x=b[0]-ux*9, y=b[1]-uy*9;
    const tip = [b,[x-uy*4,y+ux*4],[x+uy*4,y-ux*4]];
    make("polygon",{points:tip.map(point=>point.join(",")).join(" "),fill:color});
  }

  function labelLines(values, x, y, opts = {}) {
    const {step=22, ...style} = opts;
    values.forEach((value,i) => text(value,x,y+i*step,style));
  }

  function heading(value, x, y, w, h, color = navy) {
    rect(x,y,w,h,mono?white:color,mono?outline:"none",8);
    const lines=wrap(value,w-24,21,700);
    labelLines(lines,x+w/2,y+h/2+7-(lines.length-1)*12,
      {size:21,weight:700,anchor:"middle",step:24,color:mono?ink:white,fit:[x+5,y+2,x+w-5,y+h-2]});
  }

  function tile(card, x, y, w, h, tone) {
    const [dark,light,border]=tone;
    block(x,y,w,h,light,border);
    const head=wrap(card.label,w-24,18,700);
    const detail=wrap(card.note,w-24,16);
    const first=y+(h-(head.length*22+detail.length*21))/2+16;
    labelLines(head,x+12,first,{size:18,weight:700,step:22,color:dark,fit:[x+5,y+2,x+w-5,y+h-2]});
    labelLines(detail,x+12,first+head.length*22+2,{size:16,step:21,color:muted,fit:[x+5,y+2,x+w-5,y+h-2]});
  }

  function matrix() {
    const migration=spec.type==="migration-cutover";
    const rowLabel=166, gap=visual.columnGap??(migration?22:16), cw=visual.columnWidth??(migration?238:220), pitch=cw+gap;
    const left=rowLabel+16, full=left+spec.columns.length*pitch-gap;
    const headerHeight=Math.max(56,...spec.columns.map(col=>wrap(col.label,cw-24,21,700).length*24+18));
    if (migration) spec.columns.slice(1).forEach((_,i) => {
      const end = left+(i+1)*pitch;
      route([[end-gap,headerHeight/2],[end,headerHeight/2]],true);
    });
    heading(migration?"迁移阶段":"用户活动",0,0,rowLabel,headerHeight);
    spec.columns.forEach((col,i) => heading(col.label,left+i*pitch,0,cw,headerHeight,groupTone(i)[0]));
    let y=headerHeight+26, count=spec.columns.length+spec.rows.length;
    for (const [i,row] of spec.rows.entries()) {
      const measureCard = card => Math.max(migration?87:46,
        (migration?20:16)+wrap(card.label,cw-24,18,700).length*22+wrap(card.note,cw-24,16).length*21);
      const height=Math.max(82,...Object.values(row.cells).map(cards=>cards.reduce(
        (sum,card)=>sum+measureCard(card)+8,12)));
      const accent=migration && i===spec.rows.length-1 ? red : groupTone(migration?i:0);
      rect(0,y,full,height,mono?white:accent[1],rule,8);
      const rowTitle=wrap(row.label,rowLabel-24,21,700);
      const rowNote=wrap(row.note,rowLabel-24,16);
      const first=y+(height-rowTitle.length*25-rowNote.length*21)/2+16;
      labelLines(rowTitle,13,first,{size:21,weight:700,step:25,color:accent[0],fit:[7,y+4,rowLabel-5,y+height-4]});
      labelLines(rowNote,13,first+rowTitle.length*25,{size:16,step:21,color:muted,fit:[7,y+4,rowLabel-5,y+height-4]});
      spec.columns.forEach((col,j) => {
        let top=y+9;
        const base=groupTone(j);
        const cards=row.cells[col.id]||[];
        for (const card of cards) {
          const h=measureCard(card);
          const tone=migration && i===spec.rows.length-1 ? red : base;
          const x=left+j*pitch;
          tile(card,x,top,cw,h,[tone[0],migration?tone[1]:white,tone[2]]);
          rect(x+1,top+8,4,h-16,tone[0],"none",2);
          top+=h+8;
          count++;
        }
      });
      y+=height+14;
    }
    return {nodes:count,edges:migration?spec.columns.length-1:0};
  }

  function timeline() {
    const events=spec.events;
    const tones={observation:palette[0],impact:palette[2],response:red,recovery:palette[1]};
    const cardW=225, span=Math.max(1034, Math.ceil(events.length/2)*242-225);
    const start=93, end=start+span, chartW=end+93;
    const duration=events.at(-1).offset;
    const xs=events.map(event=>start+(duration?event.offset/duration:0)*span);
    const cardLeft=xs.map(x=>Math.max(0,Math.min(chartW-cardW,x-cardW/2)));
    const stack=events.map(event=>[
      wrap(event.label,cardW-24,18,700),wrap(event.note,cardW-24,16),
    ]);
    const cardH=Math.max(95,...stack.map(([head,note])=>45+head.length*22+note.length*21));
    const horizontal=spec.spacing!=="order" && duration && events.length<11 && xs.every((x,i)=>i<2 || cardLeft[i]-cardLeft[i-2]>=cardW+14)
      && xs.every((x,i)=>i===0||x-xs[i-1]>=13);
    if (!horizontal && spec.spacing==="time")
      throw new Error("事件过密，无法按真实间隔绘制。请拆分时段或明确选择 spacing: order");
    text(spec.axis,0,19,{size:19,weight:700,color:navy});
    if (horizontal) {
      const axis=cardH+87;
      route([[start-20,axis],[end+24,axis]],true);
      for (const [i,event] of events.entries()) {
        const tone=tones[event.phase||"observation"];
        const [dark,light,border]=tone;
        const x=xs[i],top=i%2?axis+51:41;
        if (i+1<events.length) route([[x,axis],[xs[i+1],axis]],false,dark);
        route([[x,axis],[x,i%2?top:top+cardH]],false,border);
        make("circle",{cx:x,cy:axis,r:6,fill:white,stroke:dark,"stroke-width":2.5});
        block(cardLeft[i],top,cardW,cardH,light,border);
        text(event.clock,cardLeft[i]+12,top+25,{size:20,weight:700,color:dark});
        labelLines(stack[i][0],cardLeft[i]+12,top+52,{size:18,weight:700,step:22});
        labelLines(stack[i][1],cardLeft[i]+12,top+52+stack[i][0].length*22,{size:16,step:21,color:muted});
      }
    } else {
      const clockW=Math.max(108,...events.map(event=>width(event.clock,17,700)+20));
      const axis=clockW+17, cardX=axis+31, w=465;
      text("按发生顺序",Math.max(cardX,width(spec.axis,19,700)+24),19,{size:15,color:muted});
      const heights=events.map(event=>Math.max(60,20+wrap(event.label,w-24,18,700).length*22+wrap(event.note,w-24,16).length*21));
      const positions=[];
      heights.fill(Math.max(...heights));
      let y=41;
      for (const h of heights) {positions.push(y);y+=h+15;}
      route([[axis,41],[axis,y-14]],true);
      events.forEach((event,i)=>{
        const top=positions[i], h=heights[i], center=top+h/2;
        const tone=tones[event.phase||"observation"];
        route([[axis,center],[cardX,center]],false,tone[2]);
        make("circle",{cx:axis,cy:center,r:5.5,fill:white,stroke:tone[0],"stroke-width":2});
        text(event.clock,clockW,center+6,{size:17,weight:700,color:tone[0],anchor:"end"});
        tile(event,cardX,top,w,h,tone);
      });
    }
    return {nodes:events.length,edges:events.length-1};
  }

  function mindMap() {
    const root=spec.root;
    const colors=mono?Array(6).fill(ink):visual.branchColors??["#679940","#178AA8","#824899","#BF4A43","#C6752C","#A88112"];
    const rootW=Math.max(223,width(root.label,32,700)+40);
    const rootH=86;
    const leaves=[];
    const levelWidths={left:[],right:[]};
    function measure(node,d,side) {
      const size=d===0?24:21;
      const length=width(node.label,size,d===0?700:400)+24;
      levelWidths[side][d]=Math.max(levelWidths[side][d]||0,d===0?148:104,length);
      return {node,depth:d,span:node.children?.length?node.children.map(child=>measure(child,d+1,side)):[]};
    }
    const populations={left:[],right:[]};
    root.children.forEach((child,i)=>populations[child.side].push({...measure(child,0,child.side),color:colors[i%colors.length]}));
    function height(node) {
      return node.span.length ? node.span.reduce((sum,child)=>sum+height(child),0) : 53;
    }
    const fullHeight=side=>populations[side].reduce((sum,branch)=>sum+height(branch)+44,0)-44;
    const center=Math.max(85,fullHeight("left")/2,fullHeight("right")/2);
    const sideExtent=side=>levelWidths[side].reduce((sum,w)=>sum+w+60,0);
    const rootX=sideExtent("left")+95;
    const midX=rootX+rootW/2;
    let edges=0;
    for (const side of ["left","right"]) {
      const sign=side==="left"?-1:1;
      const ordered=populations[side];
      const base=rootX+(sign===1?rootW:0);
      let row=center-fullHeight(side)/2+25;
      function plot(branch,x,yStart,color,from) {
        const {node,depth,span}=branch;
        const y=yStart+height(branch)/2-26.5;
        const length=levelWidths[side][depth];
        const end=x+sign*length;
        const thickness=depth===0?visual.branchWidth??6.5:3;
        const mixed=(x+from[0])/2;
        path(`M ${from[0]} ${from[1]} C ${mixed} ${from[1]}, ${mixed} ${y}, ${x} ${y}`,color,thickness);
        path(`M ${x} ${y} H ${end}`,color,depth===0?3.6:2.8);
        leaves.push({node,x,y,depth,sign});
        edges++;
        let childY=yStart;
        for (const child of span) {
          plot(child,end+sign*60,childY,color,[end,y]);
          childY+=height(child);
        }
      }
      ordered.forEach((branch,i)=>{
        const attach=center+((i-(ordered.length-1)/2)*Math.min(22,(rootH-24)/Math.max(1,ordered.length-1)));
        plot(branch,base+sign*70,row,branch.color,[base,attach]);
        row+=height(branch)+44;
      });
    }
    for (const {node,x,y,depth,sign} of leaves)
      text(node.label,x+sign*11,y-13,{size:depth===0?24:21,weight:depth===0?700:400,anchor:sign===1?"start":"end"});
    block(rootX,center-rootH/2,rootW,rootH,mono?white:navy,mono?rule:navy);
    text(root.label,midX,center+11,{color:mono?ink:white,size:32,weight:700,anchor:"middle",
      fit:[rootX+7,center-rootH/2,rootX+rootW-7,center+rootH/2]});
    return {nodes:leaves.length+1,edges};
  }

  function network() {
    const tasks=spec.groups.flatMap((group,tone)=>group.tasks.map(task=>({...task,tone})));
    const byId=new Map(tasks.map(task=>[task.id,task]));
    const count=Math.max(...tasks.map(task=>task.column))+1;
    const columns=Array.from({length:count},()=>[]);
    tasks.forEach(task=>columns[task.column].push(task));
    const links=tasks.flatMap(task=>(task.after||[]).map(id=>({from:byId.get(id),to:task})));
    const outgoing=Array.from({length:count},()=>[]);
    const incoming=Array.from({length:count},()=>[]);
    for (const edge of links) {
      outgoing[edge.from.column].push(edge);
      incoming[edge.to.column].push(edge);
    }
    // Fold terminal pairs only when the middle ranks are pure forks or joins.
    // This preserves every predecessor while keeping the first/last chain vertical.
    const ranks=columns.slice(1,-1);
    const fold=count>=5 && [0,1,count-2,count-1].every(i=>columns[i].length===1)
      && columns.every(c=>c.length && c.length<=3)
      && links.every(e=>e.to.column===e.from.column+1)
      && outgoing.slice(0,-1).every((es,i)=>es.length===columns[i].length*columns[i+1].length
        && Math.min(columns[i].length,columns[i+1].length)===1)
      && tasks.every(t=>!t.label.includes("\n"));
    if (fold && spec.foldEnds===true) {
      const cw=Math.max(visual.columnWidth??238,...tasks.map(t=>width(t.id+" "+t.label,21,650)+30));
      const h=98, pitch=cw+62;
      const band=200;
      ranks.forEach((col,i)=>col.forEach((task,k)=>{
        task.cx=cw/2+i*pitch;
        task.cy=band+h/2+(k-(col.length-1)/2)*band;
      }));
      const first=columns[0][0],last=columns.at(-1)[0];
      const a=ranks[0][0],b=ranks.at(-1)[0];
      first.cx=a.cx; last.cx=b.cx;
      first.cy=a.cy-band*.6; a.cy+=band*.6; last.cy=b.cy+band;
      for (const [u,v] of [[first,a],[b,last]])
        route([[u.cx,u.cy+h/2],[v.cx,v.cy-h/2]],true);
      for(let i=1;i<ranks.length;i++) {
        const us=ranks[i-1],vs=ranks[i],x=i*pitch-31;
        const ys=[...us,...vs].map(t=>t.cy);
        const lo=Math.min(...ys),hi=Math.max(...ys);
        if(hi>lo) route([[x,lo],[x,hi]]);
        for(const t of us) route([[t.cx+cw/2,t.cy],[x,t.cy]]);
        for(const t of vs) route([[x,t.cy],[t.cx-cw/2,t.cy]],true);
        if(us.length+vs.length>2)
          make("circle",{cx:x,cy:(us.length===1?us:vs)[0].cy,r:4.5,fill:wire});
      }
      for(const t of tasks) {
        const [dark,pale,border]=groupTone(t.tone),x=t.cx,y=t.cy;
        block(x-cw/2,y-h/2,cw,h,pale,border);
        const date=s=>s.slice(5).replace("-","/");
        text(t.id+" "+t.label,x,y+(t.start?-8:7),{size:21,weight:650,color:dark,anchor:"middle"});
        if(t.start) text(date(t.start)+(t.start===t.end?"":" – "+date(t.end)),x,y+23,
          {size:16,weight:500,anchor:"middle"});
      }
      return {nodes:tasks.length,edges:links.length};
    }
    const cw=183,h=72,yStep=106;
    const widths=columns.map((column,i)=>cw+(i===count-1?0:Math.max(45,29+11*(outgoing[i].length+incoming[i+1].filter(edge=>edge.from.column<i).length))));
    const xs=[0];
    widths.slice(0,-1).forEach(size=>xs.push(xs.at(-1)+size));
    const long=links.filter(edge=>edge.to.column-edge.from.column>1);
    const top=long.length?40+long.length*15:12;
    const explicit=tasks.flatMap(task=>task.row===undefined?[]:[task.row+1]);
    const total=Math.max(...columns.map(col=>col.length),...explicit);
    for (const column of columns) {
      const used=new Set(column.flatMap(task=>task.row===undefined?[]:[task.row]));
      let free=0;
      for (const task of column) {
        if (task.row===undefined && used.size) {
          while (used.has(free)) free++;
          task.row=free++;
        }
      }
      column.forEach((task,i)=>{
        const slot=task.row ?? i+(total-column.length)/2;
        task.x=xs[task.column];
        task.y=top+slot*yStep;
      });
    }
    const sortEndpoints=(key,opposite)=>{
      const candidates=new Map();
      for (const edge of links) {
        const id=edge[key].id;
        if (!candidates.has(id)) candidates.set(id,[]);
        candidates.get(id).push(edge);
      }
      for (const group of candidates.values()) {
        group.sort((a,b)=>a[opposite].y-b[opposite].y||a[opposite].x-b[opposite].x);
        group.forEach((edge,i)=>{
          edge[key+"Y"]=edge[key].y+h/2+(i-(group.length-1)/2)*Math.min(11,48/Math.max(1,group.length-1));
        });
      }
    };
    sortEndpoints("from","to");
    sortEndpoints("to","from");
    // A single source or a single sink may share a bus. Never connect a many-to-many subgraph.
    const drawings=[], routed=new Set();
    outgoing.forEach((fan,i)=>{
      if (fan.length<2 || fan.some(e=>e.to.column!==i+1) || incoming[i+1].length!==fan.length) return;
      const left=[...new Set(fan.map(e=>e.from))], right=[...new Set(fan.map(e=>e.to))];
      if (left.length!==1 && right.length!==1) return;
      const mid=(xs[i]+cw+xs[i+1])/2;
      const ys=[...left,...right].map(t=>t.y+h/2);
      route([[mid,Math.min(...ys)],[mid,Math.max(...ys)]]);
      for (const t of left) route([[t.x+cw,t.y+h/2],[mid,t.y+h/2]]);
      for (const t of right) route([[mid,t.y+h/2],[t.x,t.y+h/2]],true);
      for (const cy of new Set(ys)) {
        if (cy>Math.min(...ys) && cy<Math.max(...ys)) make("circle",{cx:mid,cy,r:3,fill:wire});
      }
      fan.forEach(e=>routed.add(e));
    });
    for (const edge of links) {
      if (routed.has(edge)) continue;
      const {from,to,fromY,toY}=edge;
      const px=from.x+cw, ex=to.x;
      const slot=outgoing[from.column].indexOf(edge);
      const sx=px+15+slot*11;
      let points=[[px,fromY],[ex,toY]];
      if (to.column-from.column>1) {
        const through=incoming[to.column].filter(e=>e.from.column<to.column-1);
        const tx=ex-14-through.indexOf(edge)*11;
        const y=12+long.indexOf(edge)*15;
        points=[[px,fromY],[sx,fromY],[sx,y],[tx,y],[tx,toY],[ex,toY]];
      } else if (fromY!==toY) {
        points=[[px,fromY],[sx,fromY],[sx,toY],[ex,toY]];
      }
      drawings.push(points);
    }
    for (const points of drawings) route(points,true);
    for (const task of tasks) {
      const [dark,pale,border]=groupTone(task.tone);
      const {x,y}=task;
      block(x,y,cw,h,pale,border);
      text(task.id,x+11,y+21,{size:15,weight:700,color:dark});
      if (task.start) {
        const date=task.start===task.end?task.start.slice(5):task.start.slice(5)+"–"+task.end.slice(5);
        text(date,x+cw-11,y+21,{size:14,color:muted,anchor:"end"});
      }
      const labels=wrap(task.label,cw-22,18,700);
      labelLines(labels,x+11,y+(labels.length===1?51:44),{size:18,weight:700,step:20,fit:[x+5,y+25,x+cw-6,y+h-3]});
    }
    return {nodes:tasks.length,edges:links.length};
  }

  function roadmap() {
    const {question,tracks,integration,metrics}=spec;
    const left=159, cardW=240, gap=22, pitch=cardW+gap;
    const span=Math.max(tracks.length,metrics.length,3)*pitch-gap;
    function slots(count) {
      const margin=(span-(count*pitch-gap))/2;
      return Array.from({length:count},(_,i)=>left+margin+i*pitch);
    }
    const trackX=slots(tracks.length), metricX=slots(metrics.length);
    const center=left+span/2;
    const problemY=87;
    const tileHeight=cards=>Math.max(76,...cards.map(card =>
      20+wrap(card.label,cardW-24,18,700).length*22+wrap(card.note,cardW-24,16).length*21));
    const problemH=tileHeight(tracks.map(track=>track.issue));
    const goalY=problemY+problemH+32;
    const goalH=tileHeight(tracks.map(track=>track.goal));
    const trialY=goalY+goalH+32;
    const trialHead=Math.max(44,...tracks.map(track=>wrap(track.experiment.label,cardW-24,21,700).length*24+12));
    const itemHeight=(value,w)=>Math.max(32,wrap(value,w-14,16,600).length*20+10);
    const trialH=trialHead+20+Math.max(...tracks.map(track =>
      track.experiment.items.reduce((sum,value)=>sum+itemHeight(value,cardW-22)+7,0)));
    const integrateY=trialY+trialH+47;
    const chips=Math.min(3,integration.items.length), chipGap=14;
    const chipW=(span-34-(chips-1)*chipGap)/chips;
    const chipH=Math.max(40,...integration.items.map(value=>itemHeight(value,chipW)));
    const integrateH=72+Math.ceil(integration.items.length/chips)*(chipH+9);
    const metricY=integrateY+integrateH+41;
    const metricH=Math.max(114,...metrics.map(item=>54+
      wrap(item.note,cardW-26,16).length*20+wrap(item.criterion,cardW-26,15).length*21));
    const mainH=Math.max(52,wrap(question.label,span-24,21,700).length*24+16);
    const lift=mainH-52;

    function fork(start, end, entries, incoming) {
      const xs=entries.map(x=>x+cardW/2);
      const mid=(start+end)/2;
      route([[Math.min(center,...xs),mid],[Math.max(center,...xs),mid]]);
      if (incoming) {
        xs.forEach(x=>route([[x,start],[x,mid]]));
        route([[center,mid],[center,end]],true);
        make("circle",{cx:center,cy:mid,r:3,fill:wire});
      } else {
        route([[center,start],[center,mid]]);
        xs.forEach(x=>route([[x,mid],[x,end]],true));
      }
    }
    fork(mainH,problemY+lift,trackX,false);
    fork(trialY+trialH+lift,integrateY+lift,trackX,true);
    fork(integrateY+integrateH+lift,metricY+lift,metricX,false);
    heading(question.label,left,0,span,mainH,navy);

    const rows=[
      ["技术难点",problemY,problemH],["研究目标",goalY,goalH],["并行实验",trialY,trialH],
      ["方案集成",integrateY,integrateH],["评价指标",metricY,metricH],
    ];
    for (const [label,y,h] of rows) {
      block(0,y+lift,138,h,palette[0][1],palette[0][2]);
      text(label,69,y+lift+h/2+7,{size:21,weight:700,color:palette[0][0],anchor:"middle"});
    }
    tracks.forEach((track,i)=>{
      const x=trackX[i], tone=groupTone(i);
      const midX=x+cardW/2;
      route([[midX,problemY+problemH+lift],[midX,goalY+lift]],true);
      route([[midX,goalY+goalH+lift],[midX,trialY+lift]],true);
      tile(track.issue,x,problemY+lift,cardW,problemH,tone);
      tile(track.goal,x,goalY+lift,cardW,goalH,tone);
      block(x,trialY+lift,cardW,trialH,white,tone[2]);
      heading(track.experiment.label,x,trialY+lift,cardW,trialHead,tone[0]);
      let cursor=trialY+lift+trialHead+11;
      for (const value of track.experiment.items) {
        const w=cardW-22,h=itemHeight(value,w);
        rect(x+11,cursor,w,h,tone[1],"none",5);
        labelLines(wrap(value,w-14,16,600),midX,cursor+22,
          {size:16,weight:600,anchor:"middle",step:20,fit:[x+15,cursor+2,x+cardW-15,cursor+h-2]});
        cursor+=h+7;
      }
    });
    block(left,integrateY+lift,span,integrateH,palette[0][1],palette[0][2]);
    text(integration.label,center,integrateY+lift+35,{size:23,weight:700,anchor:"middle",color:palette[0][0],
      fit:[left+8,integrateY+lift+7,left+span-8,integrateY+lift+49]});
    integration.items.forEach((value,i)=>{
      const x=left+17+i%chips*(chipW+chipGap), y=integrateY+lift+58+Math.floor(i/chips)*(chipH+9);
      block(x,y,chipW,chipH,white,palette[0][2]);
      labelLines(wrap(value,chipW-14,16,600),x+chipW/2,y+24,
        {size:16,weight:700,color:palette[0][0],anchor:"middle",step:20,fit:[x+4,y+3,x+chipW-4,y+chipH-2]});
    });
    metrics.forEach((item,i)=>{
      const x=metricX[i],y=metricY+lift,[dark,pale,border]=palette[0];
      block(x,y,cardW,metricH,white,border);
      rect(x+1,y+1,cardW-2,39,pale,"none",7);
      text(item.label,x+cardW/2,y+28,{size:19,weight:700,color:dark,anchor:"middle",fit:[x+6,y+2,x+cardW-6,y+38]});
      const note=wrap(item.note,cardW-24,16);
      labelLines(note,x+cardW/2,y+64,{size:16,anchor:"middle",step:20});
      labelLines(wrap(item.criterion,cardW-24,15),x+cardW/2,y+65+note.length*20,
        {size:15,color:muted,anchor:"middle",step:20,fit:[x+6,y+62,x+cardW-6,y+metricH-2]});
    });
    return {nodes:2+tracks.length*3+metrics.length,edges:4*tracks.length+metrics.length};
  }

  function framework() {
    const sideW=165, methodW=233, middleX=sideW+25;
    const middleW=Math.max(645,...spec.phases.map(phase=>phase.content.cards?
      phase.content.cards.length*199+32:phase.content.timeline.length*126+32));
    const methodX=middleX+middleW+25;
    heading("研究主线",0,0,sideW,45);
    heading("研究内容",middleX,0,middleW,45);
    heading("研究方法",methodX,0,methodW,45);
    const phases=[];
    let cursor=60;
    spec.phases.forEach((phase,i)=>{
      const {content,method}=phase;
      const [dark,pale,border]=groupTone(i);
      const cards=content.cards||[];
      const events=content.timeline||[];
      const sideTitle=wrap(phase.label,sideW-20,20,700);
      const sideNote=wrap(phase.note,sideW-22,15);
      const methodTitle=wrap(method.label,methodW-20,18,700);
      const methodItems=method.items.flatMap(value=>wrap(value,methodW-34,16).map((row,index)=>({row,first:index===0})));
      const cardW=cards.length?(middleW-34-(cards.length-1)*10)/cards.length:0;
      const cardH=cards.length?Math.max(...cards.map(card=>
        22+wrap(card.label,cardW-20,17,700).length*22+
        card.items.flatMap(item=>wrap(item,cardW-20,16)).length*22)):0;
      const note=wrap(content.note,middleW-28,16);
      const h=Math.max(153,
        72+cardH+note.length*22,
        events.length?140+note.length*22:0,
        55+methodTitle.length*24+methodItems.length*23,
        44+sideTitle.length*24+sideNote.length*21);
      const top=cursor;
      const y=top+h/2;
      phases.push({top,h});
      block(0,top,sideW,h,pale,border);
      block(middleX,top,middleW,h,white,border);
      block(methodX,top,methodW,h,white,border);
      route([[sideW,y],[middleX,y]],true,wire);
      path(`M ${middleX+middleW} ${y} H ${methodX}`,outline,1.5);
      text(String(i+1),sideW/2,top+31,{size:16,weight:700,anchor:"middle",color:dark});
      labelLines(sideTitle,sideW/2,top+61,{size:20,weight:700,anchor:"middle",step:24,color:dark});
      labelLines(sideNote,sideW/2,top+62+sideTitle.length*24,{size:15,anchor:"middle",step:21,color:muted});
      rect(middleX+1,top+1,middleW-2,45,pale,"none",8);
      const labelWidth=width(content.label,21,700);
      const bandW=Math.max(146,labelWidth+28);
      heading(content.label,middleX,top,bandW,45,dark);
      if (content.prompt) text(content.prompt,middleX+bandW+16,top+30,{size:17,weight:700,color:dark,
        fit:[middleX+bandW+8,top+3,middleX+middleW-6,top+43]});
      if (events.length) {
        const step=(middleW-70)/events.length;
        const x0=middleX+35+step/2;
        const axis=top+102;
        if (events.length>1) route([[x0,axis],[x0+(events.length-1)*step,axis]],false,border);
        events.forEach((event,j)=>{
          const x=x0+j*step;
          text(event.time,x,axis-14,{size:18,weight:700,anchor:"middle",color:dark});
          make("circle",{cx:x,cy:axis,r:4.5,fill:white,stroke:dark,"stroke-width":1.6});
          text(event.label,x,axis+25,{size:17,anchor:"middle",fit:[x-step/2+3,axis+6,x+step/2-3,axis+47]});
        });
      } else {
        cards.forEach((card,j)=>{
          const x=middleX+17+j*(cardW+10),y=top+58;
          block(x,y,cardW,cardH,pale,border);
          const title=wrap(card.label,cardW-20,17,700);
          labelLines(title,x+10,y+24,{size:17,weight:700,color:dark,step:22});
          const details=card.items.flatMap(item=>wrap(item,cardW-20,16));
          labelLines(details,x+10,y+24+title.length*22,{size:16,color:ink,step:22,
            fit:[x+5,y+2,x+cardW-5,y+cardH-2]});
        });
      }
      labelLines(note,middleX+17,top+73+cardH+(events.length?63:0),{size:16,step:22,color:muted,
        fit:[middleX+9,top+45,middleX+middleW-9,top+h-3]});
      rect(methodX+9,top+12,methodW-18,methodTitle.length*24+13,pale,"none",6);
      labelLines(methodTitle,methodX+methodW/2,top+35,
        {size:18,weight:700,anchor:"middle",step:24,color:dark});
      methodItems.forEach(({row,first},j)=>{
        const y=top+34+methodTitle.length*24+j*23;
        if (first) make("circle",{cx:methodX+16,cy:y-5,r:2.4,fill:dark});
        text(row,methodX+25,y,{size:16,color:muted,fit:[methodX+23,top,methodX+methodW-6,top+h-2]});
      });
      cursor+=h+25;
    });
    phases.slice(1).forEach((current,i)=>{
      const prev=phases[i];
      for (const x of [sideW/2,middleX+middleW/2])
        route([[x,prev.top+prev.h+2],[x,current.top-2]],true);
    });
    return {nodes:spec.phases.length*3,edges:spec.phases.length*2+(spec.phases.length-1)*2};
  }

  const draw = {
    "story-map":matrix, "migration-cutover":matrix, "incident-timeline":timeline, "mind-map":mindMap,
    "dependency-network":network, "research-roadmap":roadmap, "research-framework":framework,
  }[spec.type];
  return {...draw(),paths};
};
