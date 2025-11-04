from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.schemas import AlertRuleResponse, AlertRuleCreate, AlertRuleUpdate, RuleEvaluationRequest, RuleEvaluationResponse
from app.services.rule_engine import RuleEngine
from app.crud import get_alert_rules, get_alert_rule, create_alert_rule
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# Global rule engine instance (would be injected via dependency)
rule_engine: Optional[RuleEngine] = None

def get_rule_engine() -> RuleEngine:
    """Dependency to get rule engine instance"""
    if rule_engine is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Rule engine not available"
        )
    return rule_engine

@router.get("/", response_model=List[AlertRuleResponse])
async def list_alert_rules(
    active_only: bool = True,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get list of alert rules"""
    try:
        rules = get_alert_rules(db, active_only=active_only, skip=skip, limit=limit)
        return rules
    except Exception as e:
        logger.error(f"Error listing alert rules: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve alert rules"
        )

@router.get("/{rule_id}", response_model=AlertRuleResponse)
async def get_alert_rule_by_id(rule_id: int, db: Session = Depends(get_db)):
    """Get alert rule by ID"""
    rule = get_alert_rule(db, rule_id)
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert rule not found"
        )
    return rule

@router.post("/", response_model=AlertRuleResponse)
async def create_alert_rule(
    rule_data: AlertRuleCreate,
    db: Session = Depends(get_db),
    engine: RuleEngine = Depends(get_rule_engine)
):
    """Create a new alert rule"""
    try:
        rule = create_alert_rule(db, rule_data.dict())
        logger.info(f"Created alert rule: {rule.name}")
        
        # Add rule to rule engine if active
        if rule.is_active:
            await engine.add_rule(rule)
        
        return rule
        
    except Exception as e:
        logger.error(f"Error creating alert rule: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create alert rule"
        )

@router.put("/{rule_id}", response_model=AlertRuleResponse)
async def update_alert_rule(
    rule_id: int, 
    rule_update: AlertRuleUpdate,
    db: Session = Depends(get_db),
    engine: RuleEngine = Depends(get_rule_engine)
):
    """Update alert rule"""
    try:
        from app.crud import update_alert_rule
        
        rule = update_alert_rule(db, rule_id, rule_update.dict(exclude_unset=True))
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert rule not found"
            )
        
        # Update rule in rule engine
        if rule.is_active:
            await engine.add_rule(rule)
        else:
            await engine.remove_rule(rule_id)
        
        logger.info(f"Updated alert rule: {rule_id}")
        return rule
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating alert rule: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update alert rule"
        )

@router.post("/{rule_id}/toggle")
async def toggle_alert_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    engine: RuleEngine = Depends(get_rule_engine)
):
    """Toggle alert rule active status"""
    try:
        from app.crud import get_alert_rule, update_alert_rule
        
        rule = get_alert_rule(db, rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert rule not found"
            )
        
        new_status = not rule.is_active
        rule = update_alert_rule(db, rule_id, {"is_active": new_status})
        
        # Update rule in rule engine
        if new_status:
            await engine.add_rule(rule)
        else:
            await engine.remove_rule(rule_id)
        
        status_text = "activated" if new_status else "deactivated"
        logger.info(f"{status_text} alert rule: {rule_id}")
        
        return {"message": f"Alert rule {status_text}"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error toggling alert rule: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to toggle alert rule"
        )

@router.post("/evaluate", response_model=RuleEvaluationResponse)
async def evaluate_rule(
    evaluation_request: RuleEvaluationRequest,
    engine: RuleEngine = Depends(get_rule_engine)
):
    """Evaluate a metric against alert rules"""
    try:
        result = await engine.evaluate_metric(evaluation_request)
        return RuleEvaluationResponse(**result)
        
    except Exception as e:
        logger.error(f"Error evaluating rule: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Rule evaluation failed: {str(e)}"
        )

@router.post("/reload")
async def reload_rules(engine: RuleEngine = Depends(get_rule_engine)):
    """Reload all rules from database"""
    try:
        await engine.reload_rules()
        return {"message": "Rules reloaded successfully"}
        
    except Exception as e:
        logger.error(f"Error reloading rules: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reload rules"
        )

@router.get("/engine/stats")
async def get_rule_engine_stats(engine: RuleEngine = Depends(get_rule_engine)):
    """Get rule engine statistics"""
    try:
        stats = engine.get_engine_stats()
        return stats
        
    except Exception as e:
        logger.error(f"Error getting rule engine stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get rule engine statistics"
        )

@router.delete("/{rule_id}")
async def delete_alert_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    engine: RuleEngine = Depends(get_rule_engine)
):
    """Delete alert rule"""
    try:
        from app.crud import delete_alert_rule
        
        # Remove from rule engine first
        await engine.remove_rule(rule_id)
        
        success = delete_alert_rule(db, rule_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert rule not found"
            )
        
        logger.info(f"Deleted alert rule: {rule_id}")
        return {"message": "Alert rule deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting alert rule: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete alert rule"
        )