# RDS SSM Port Forwarding Tunnel
# Usage: .\scripts\db-tunnel.ps1
# Connection: 127.0.0.1:3307 (DBeaver / TablePlus etc)

$CLUSTER = "fastapi-tutorial-dev-cluster"
$LOCAL_PORT = "3307"
$DB_PORT = "3306"

Write-Host "Fetching Task ID..."
$TASK_ARN = aws ecs list-tasks --cluster $CLUSTER --query "taskArns[0]" --output text

if (-not $TASK_ARN -or $TASK_ARN -eq "None") {
    Write-Error "ECS task not found. Please verify that a task is running."
    exit 1
}

$TASK_ID = $TASK_ARN.Split("/")[-1]
Write-Host "Task ID: $TASK_ID"

Write-Host "Fetching Container Runtime ID..."
$RUNTIME_ID = aws ecs describe-tasks `
    --cluster $CLUSTER `
    --tasks $TASK_ARN `
    --query "tasks[0].containers[0].runtimeId" `
    --output text

if (-not $RUNTIME_ID -or $RUNTIME_ID -eq "None") {
    Write-Error "Failed to retrieve container runtime ID."
    exit 1
}

Write-Host "Container Runtime ID: $RUNTIME_ID"

Write-Host "Fetching RDS endpoint..."
$RDS_HOST = aws rds describe-db-instances `
    --query "DBInstances[0].Endpoint.Address" `
    --output text

if (-not $RDS_HOST -or $RDS_HOST -eq "None") {
    Write-Error "Failed to retrieve RDS endpoint."
    exit 1
}

Write-Host "RDS Endpoint: $RDS_HOST"

$TARGET = "ecs:${CLUSTER}_${TASK_ID}_${RUNTIME_ID}"
Write-Host ""
Write-Host "Starting tunnel..."
Write-Host "Connection target: 127.0.0.1:${LOCAL_PORT}"
Write-Host "Press Ctrl+C to exit"
Write-Host ""

aws ssm start-session `
    --target $TARGET `
    --document-name AWS-StartPortForwardingSessionToRemoteHost `
    --parameters host=$RDS_HOST,portNumber=$DB_PORT,localPortNumber=$LOCAL_PORT