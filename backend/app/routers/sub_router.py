"""Animal catalogue and monthly animal subscription routes."""

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import Animal, Pass, Subscription, User
from app.schemas import AnimalOut, MySubscriptionOut, PassOut, SubscriptionCreate, SubscriptionOut
from app.services.qr_service import make_qr_data_url

router = APIRouter(prefix="/api", tags=["animal subscriptions"])


@router.get("/animals", response_model=list[AnimalOut])
def list_animals(db: Session = Depends(get_db)):
    return list(db.scalars(select(Animal).where(Animal.is_active.is_(True)).order_by(Animal.name)))


@router.post("/subscriptions", response_model=SubscriptionOut, status_code=status.HTTP_201_CREATED)
def subscribe(
    data: SubscriptionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.visitor_type != "INDIAN":
        raise HTTPException(status_code=403, detail="Animal subscriptions are available to Indian visitors only")
    animal = db.get(Animal, data.animal_id)
    if animal is None or not animal.is_active:
        raise HTTPException(status_code=404, detail="Animal not found")
    today = date.today()
    subscription = Subscription(
        user_id=user.id,
        animal_id=animal.id,
        start_date=today,
        next_renewal_date=today + timedelta(days=30),
        status="ACTIVE",
    )
    db.add(subscription)
    try:
        db.flush()
        pass_item = Pass(
            user_id=user.id,
            subscription_id=subscription.id,
            pass_category="MONTHLY_SUB_PASS",
            valid_until=today + timedelta(days=30),
        )
        db.add(pass_item)
        db.commit()
        db.refresh(subscription)
        return subscription
    except Exception:
        db.rollback()
        raise


@router.get("/subscriptions/mine", response_model=list[MySubscriptionOut])
def my_subscriptions(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    subscriptions = db.scalars(
        select(Subscription)
        .options(selectinload(Subscription.animal), selectinload(Subscription.passes))
        .where(Subscription.user_id == user.id)
        .order_by(Subscription.created_at.desc())
        .limit(100)
    ).all()
    today = date.today()
    results = []
    for subscription in subscriptions:
        pass_item = subscription.passes[0] if subscription.passes else None
        if pass_item is None:
            pass_status = "MISSING"
        elif pass_item.is_used:
            pass_status = "USED"
        elif pass_item.valid_until < today:
            pass_status = "EXPIRED"
        else:
            pass_status = "VALID"
        base = SubscriptionOut.model_validate(subscription).model_dump()
        results.append(MySubscriptionOut(
            **base,
            animal_name=subscription.animal.name,
            species=subscription.animal.species,
            monthly_fee=subscription.animal.monthly_fee,
            pass_expiry_date=pass_item.valid_until if pass_item else None,
            pass_status=pass_status,
        ))
    return results


@router.get("/subscriptions/mine/passes", response_model=list[PassOut])
def subscription_passes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    passes = db.scalars(
        select(Pass).where(Pass.user_id == user.id, Pass.subscription_id.is_not(None)).order_by(Pass.created_at.desc())
    ).all()
    return [PassOut.model_validate(item).model_copy(update={"qr_code": make_qr_data_url(item.qr_token)}) for item in passes]
