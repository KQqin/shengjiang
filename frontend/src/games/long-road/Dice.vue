<script setup>
defineProps({value:Number,rolling:Boolean})
const inverse=f=>f.replace(/-?\d+/,m=>String(-Number(m)))
const faces=['rotateY(0deg)','rotateY(90deg)','rotateX(90deg)','rotateX(-90deg)','rotateY(-90deg)','rotateY(180deg)']
const pips=[[5],[1,9],[1,5,9],[1,3,7,9],[1,3,5,7,9],[1,3,4,6,7,9]]
</script>
<template><div class="die"><div class="cube" :class="{rolling}" :style="{transform:inverse(faces[value-1])}"><div v-for="(f,i) in faces" :key="i" :style="{transform:f+' translateZ(3em)'}"><i v-for="j in 9" :key="j" :class="{pip:pips[i].includes(j)}"></i></div></div></div></template>
