<script setup>
import Tide from '../games/tide/Tide.vue'
function exit(){
 if(getCurrentPages().length>1)uni.navigateBack()
 else uni.reLaunch({url:'/pages/index'})
}
</script>
<template><Tide @exit="exit" /></template>
