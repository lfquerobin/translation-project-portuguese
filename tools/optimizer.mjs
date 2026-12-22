import {fit as compose} from './layout.mjs';
import {fontAt} from './typography.mjs';
import {critique} from './critic.mjs';

export function fit(ctx,p,W,r,book) {
  const {alternatives,...initial}=compose(ctx,p,W,r,book);
  const plans=[initial,...alternatives];
  const trials=[];
  let selected=-1;
  for(const [index,plan] of plans.entries()) {
    const {size,family,lines}=plan;
    const result=critique(plan,p,W,r);
    trials.push({size,family,lines:lines.map(l=>l.str),...result});
    if(!result.safe) continue;
    if(selected<0 || result.score>trials[selected].score+.5) selected=index;
  }
  if(selected<0) throw Error('optimizer.overflow');
  const winner=plans[selected];
  ctx.font=fontAt(winner);
  const {score,metrics,warnings}=trials[selected];
  return {...winner,optimization:{
    score,metrics,warnings,review:warnings.length>0,selected,attempts:trials.length,
    corrected:selected!==0,alternatives:trials,
    manualReview:['meaning','speaker','tone','readingOrder','glyphs']
  }};
}
